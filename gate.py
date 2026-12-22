import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import stat
import subprocess
import sys
import urllib.request
import zipfile

REPO = "starsinc1708/Loom"
SHA = "33f9da0aa24248da943d014e0f8db3472d52d17d"
TREE = "c998d9850941221d0db665aa2753560d19f13d3f"
PARENT = "4b64cb585eab73d61596cb03e6b97a18821df3f9"
RUN, JOB, ID = 51181035198, 158075307991, 17598748749
SIZE = 141572460
DIGEST = "ed69bd2769b918ae804c6ac668f69f50b2b3a222408ad317983366ee01aae551"
NAME = "LoomDesktop-windows-latest"
API = f"https://api.github.com/repos/{REPO}"

def need(condition, reason):
    if not condition:
        raise SystemExit(reason)

def sha256(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()

def gh(path):
    request = urllib.request.Request(API + path, headers={"Accept":"application/vnd.github+json",
        "Authorization":"Bearer " + os.environ["GH_READ"],"User-Agent":"Loom-fork-validation"})
    with urllib.request.urlopen(request,timeout=30) as reply:
        return json.load(reply)

def validate_metadata():
    commit = gh(f"/git/commits/{SHA}")
    need(commit["sha"] == SHA and commit["tree"]["sha"] == TREE
         and [p["sha"] for p in commit["parents"]] == [PARENT],"candidate tree/parent mismatch")
    job = gh(f"/actions/jobs/{JOB}")
    need((job["id"],job["run_id"],job["head_sha"],job["status"],job["conclusion"],job["name"])
         == (JOB,RUN,SHA,"completed","success","LoomDesktop on windows-latest"),"wrong or unsuccessful package job")
    item=gh(f"/actions/artifacts/{ID}")
    run=item["workflow_run"]
    need((item["id"],item["name"],item["expired"],item["size_in_bytes"],item["digest"])
         == (ID,NAME,False,SIZE,"sha256:"+DIGEST),"artifact ID, expiry, size or digest mismatch")
    need((run["id"],run["repository_id"],run["head_repository_id"],run["head_sha"])
         == (RUN,1507719446,1507719446,SHA),"artifact belongs to a different source")

def unpack(path, destination):
    with zipfile.ZipFile(path) as z:
        members = z.infolist()
        need(sum(i.file_size for i in members) <= 6*(1<<30),"unexpected expanded size")
        names=set()
        for i in members:
            s=i.filename
            p=PurePosixPath(s)
            need(not p.is_absolute() and ".." not in p.parts and ":" not in s and "\\" not in s
                 and not stat.S_ISLNK(i.external_attr >> 16) and str(p).casefold() not in names,
                 "unexpected or repeated zip path")
            names.add(str(p).casefold())
        need({"loom_gpui.dll","loomdesktop.exe"}.issubset(names),"missing packaged binary")
        z.extractall(destination)

def main(stage):
    need(os.environ.get("GITHUB_REPOSITORY") == REPO and os.environ.get("RUNNER_OS")=="Windows","fork Windows job only")
    tmp = Path(os.environ["RUNNER_TEMP"])/"exact-theme-17598748749"
    package = tmp/"package"
    if stage=="fetch":
        validate_metadata()
        tmp.mkdir()
        archive=tmp/"package.zip"
        config='header = "Authorization: Bearer ' + os.environ["GH_READ"] + '"\n'
        subprocess.run(["curl.exe","--config","-","--fail","--location","--silent","--show-error",
            "--proto","=https","--proto-redir","=https","--max-time","360","--output",str(archive),
            f"{API}/actions/artifacts/{ID}/zip"],input=config,text=True,check=True)
        need(archive.stat().st_size==SIZE and sha256(archive)==DIGEST,"downloaded zip size/digest mismatch")
        unpack(archive,package)
        print(f"Verified {ID}; {SIZE} bytes, sha256={DIGEST}, {SHA}, package job {JOB}")
        return
    need(stage=="run","expected fetch or run")
    probe=Path(__file__).with_name("verify-packaged.py").resolve()
    need(sha256(probe)=="e394c4f51482a3dcb9a27d608b4fce32019a85387e73fba8a3c97f6141644026","probe drift")
    exe=package/"LoomDesktop.exe"
    res=subprocess.run([sys.executable,"-I",str(probe),str(exe)],cwd=package,capture_output=True,text=True,timeout=210)
    print(res.stdout,end=""); print(res.stderr,end="",file=sys.stderr)
    expected=[f"LoomDesktop: event probe(false, 0, {v}, false)" for v in (1,2)]
    need(res.returncode==0 and res.stdout.splitlines()==expected, f"Windows package probe failed (exit {res.returncode})")
    verdict=f"Windows {SHA}: 2/2 packaged events from distinct runs, screenshots created, exit 0. Archive {ID} sha256={DIGEST}; executable sha256={sha256(exe)}."
    print(verdict)
    with open(os.environ["GITHUB_STEP_SUMMARY"],"a") as out:
        print(verdict,file=out)

if __name__=="__main__":
    main(sys.argv[1])
