"""One-time harness: candidate and base source trees are never patched."""
from collections import Counter
import os
from pathlib import Path
import re
import subprocess
import sys

CONFIG = {
    ("media", "candidate"): {"MediaDataTests": 6, "PortableMediaDataTests": 4},
    ("media", "baseline"): {"MediaDataTests": 8},
    ("theme", "candidate"): {"ThemeSourceTests": 3, "ThemeComponentsTests": 1, "ThemeSwitchCostTests": 25},
    ("theme", "baseline"): {"ThemeSourceTests": 3, "ThemeSwitchCostTests": 25},
}
def expected_names(root, scope, kind):
    expected = set()
    for suite, count in CONFIG[scope, kind].items():
        files = list((root / "Tests/LoomUITests").rglob(suite + ".swift"))
        if len(files) != 1:
            raise ValueError(f"{suite}: expected one source, found {files}")
        names = re.findall(r"^\s*func\s+(test\w+)\s*\(", files[0].read_text(), re.M)
        if len(names) != count or len(set(names)) != count:
            raise ValueError(f"{suite}: expected exactly {count}, found {names}")
        expected.update((suite, n) for n in names)
    return expected

def observed_names(log):
    # Xcode XCTest uses Objective-C descriptions; corelibs and some toolchains use dotted names.
    patterns = [
        r"Test Case '-\[(?:[\w.]+\.)?(\w+)\s+(test\w+)\]' passed(?:\s|$)",
        r"Test Case '(?:[\w.]+\.)?(\w+)\.(test\w+)' passed(?:\s|$)",
    ]
    return Counter(pair for pattern in patterns for pair in re.findall(pattern, log))

def main():
    directory, scope, kind = sys.argv[1:]
    root = Path(directory).resolve()
    expected = expected_names(root, scope, kind)
    suites = "|".join(CONFIG[scope, kind])
    rx = rf"LoomUITests\.({suites})/"
    env = os.environ.copy()
    env.pop("LOOM_PORTABLE", None)
    cmd = ["xcrun", "swift", "test", "--filter", rx, "-Xswiftc", "-Xfrontend",
           "-Xswiftc", "-disable-round-trip-debug-types"]
    print(f"{kind}: {root}, expected {len(expected)} tests, command {cmd}", flush=True)
    proc = subprocess.Popen(cmd, cwd=root, env=env, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, text=True, errors="replace")
    chunks = []
    for line in proc.stdout:
        print(line, end="", flush=True)
        if "Test Case " in line:
            chunks.append(line)
    code = proc.wait()
    seen = observed_names("".join(chunks))
    correct = len({key for key, n in seen.items() if key in expected and n == 1})
    missing = sorted(expected - seen.keys())
    extra = sorted(seen.keys() - expected)
    repeated = sorted(key for key, n in seen.items() if n != 1)
    sha = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip()
    verdict = f"{scope} {kind} {sha}: named XCTest passes {correct}/{len(expected)}; swift exit {code}; missing={missing}, extra={extra}, repeated={repeated}"
    print(verdict)
    if os.getenv("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as summary:
            print(verdict, file=summary)
    return 0 if code == 0 and seen == Counter(expected) else 1

if __name__ == "__main__":
    sys.exit(main())
