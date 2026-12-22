from collections import Counter
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

METHODS = {
    "smoke": {"MediaDataTests": 1},
    "baseline": {"MediaDataTests": 8},
    "candidate": {"MediaDataTests": 6, "PortableMediaDataTests": 4},
}
def require(test, reason):
    if not test:
        raise SystemExit(reason)
def parsed(log):
    formats=[r"Test Case '-\[(?:[\w.]+\.)?(\w+)\s+(test\w+)\]' passed(?:\s|$)",
             r"Test Case '(?:[\w.]+\.)?(\w+)\.(test\w+)' passed(?:\s|$)"]
    return Counter(pair for pattern in formats for pair in re.findall(pattern,log))
def graph(root, env):
    manifest=json.loads(subprocess.check_output(["xcrun","swift","package","dump-package"],cwd=root,env=env))
    targets={t["name"]:t for t in manifest["targets"]}
    require("LoomTests" in targets and "LoomUITests" in targets,"Missing native or unrelated test target")
    require("LoomUIPortableTests" not in targets,"macOS native root package not active")
    def dependencies(t):
        names=set()
        for d in [*t.get("dependencies",[]),*(t.get("pluginUsages") or [])]:
            for typ,args in d.items():
                if typ in {"byName","target","product","plugin"} and args and isinstance(args[0],str):
                    names.add(args[0])
        return names
    seen=set()
    todo=["LoomUITests"]
    while todo:
        key=todo.pop()
        if key in seen: continue
        seen.add(key)
        if key in targets: todo.extend(dependencies(targets[key])-seen)
    require({"LoomUITests","LoomUI","LoomLayoutPlans","LoomPlans","loom-plans"}.issubset(seen)
            and "LoomTests" not in seen,"Unexpected LoomUITests dependency graph: "+str(sorted(seen)))
    print("Both targets present; declared LoomUITests dependency graph:",sorted(seen), flush=True)
def main(kind,directory):
    root=Path(directory).resolve()
    env=os.environ.copy()
    env.pop("LOOM_PORTABLE",None)
    build=Path(tempfile.mkdtemp(prefix="loom-native-product-"+kind+"-",dir=env["RUNNER_TEMP"]))
    if kind!="smoke":
        graph(root,env)
        syntax="Tests/LoomTests/SyntaxAPITests.swift"
        require(subprocess.check_output(["git","hash-object",syntax],cwd=root,text=True).strip()=="258f8a32c2edfc5a4fc80d0b8d603d1d653772db","Unchanged general test source missing")
        require((root/syntax).is_file(),"Unrelated test target removed")
    expected=set()
    for c,count in METHODS[kind].items():
        if kind=="smoke":
            expected.add((c,"testActualProduct"))
            continue
        items=list((root/"Tests/LoomUITests").rglob(c+".swift"))
        require(len(items)==1,f"Missing source for {c}")
        names=re.findall(r"^\s*func\s+(test\w+)\s*\(",items[0].read_text(),re.M)
        require(len(names)==len(set(names))==count,f"Unexpected methods in {c}")
        expected.update((c,n) for n in names)
    wanted="|".join(METHODS[kind])
    cmd=["xcrun","swift","test","--build-system","swiftbuild","--test-product","LoomUITests",
         "--scratch-path",str(build),"--filter",rf"LoomUITests\.({wanted})/","-Xswiftc","-Xfrontend","-Xswiftc","-disable-round-trip-debug-types"]
    print(cmd,flush=True)
    p=subprocess.Popen(cmd,cwd=root,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,errors="replace")
    chunks=[]
    for line in p.stdout:
        print(line,end="",flush=True)
        if "Test Case " in line: chunks.append(line)
    code=p.wait()
    seen=parsed("".join(chunks))
    absent=sorted(expected - seen.keys())
    extra=sorted(seen.keys() - expected)
    repeated=sorted(x for x,n in seen.items() if n!=1)
    verdict=f"{kind}: {len(expected)-len(absent)}/{len(expected)} named tests seen, SwiftPM exit {code}, missing={absent}, extra={extra}, repeated={repeated}"
    print(verdict)
    with open(env["GITHUB_STEP_SUMMARY"],"a") as out: print(verdict,file=out)
    require(code==0 and seen==Counter(expected), "Actual native XCTest gate failed")
    require(not any(build.rglob("SyntaxAPITests.o")) and not any(build.rglob("LoomTests.xctest")), "Unexpected general test compilation")
    real=[b for b in build.rglob("LoomUITests.xctest") if b.is_dir() and (b/"Contents/MacOS/LoomUITests").is_file()]
    require(bool(real),"No actual Darwin LoomUITests XCTest bundle in fresh build")
    if kind=="smoke":
        require(any(f.is_file() for f in build.rglob("Generated.swift")),"Independent plugin witness missing")
    else:
        expected_plans={f.stem+".loomb" for f in (root/"Sources/LoomLayoutPlans/Plans").glob("*.loom")}
        require(len(expected_plans)==7,"Unexpected number of source layout plans")
        bundles=[p for p in build.rglob("*LoomLayoutPlans*.bundle") if p.is_dir()]
        complete=[b for b in bundles if expected_plans=={p.name for p in b.rglob("*.loomb") if p.is_file() and p.stat().st_size>0}]
        require(bool(complete),"Missing seven build-tool-generated resources from the real LoomUI dependency")
        require(not subprocess.check_output(["git","status","--short","--untracked-files=no"],cwd=root),"Tracked source tree changed")
        print("Source unmodified, unrelated root test not compiled. Stock plugin bundled 7/7 layout plans:",complete[0])
    with open(env["GITHUB_STEP_SUMMARY"],"a") as out:
        print(f"{kind}: actual Darwin test product, plugin/resource and scope checks passed.",file=out)
if __name__=="__main__":
    main(*sys.argv[1:])
