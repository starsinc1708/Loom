from collections import Counter
import os
from pathlib import Path
import re
import subprocess
import sys

SUITES = {"SearchTests": 33, "NativeSnapshotTests": 3}
CASE = re.compile(r"Test Case '(?:-\[(?:[\w.]+\.)?(\w+) (test\w+)\]|(?:[\w.]+\.)?(\w+)\.(test\w+))' (passed|failed|skipped)\b")


def expected(root):
    cases = []
    for suite, count in SUITES.items():
        path = root / "Tests/LoomUITests" / (suite + ".swift")
        names = re.findall(r"^\s*(?:@[\w.]+\s+)*func\s+(test\w+)\s*\(", path.read_text(), re.M)
        if len(set(names)) != count or len(names) != count:
            raise ValueError(f"{suite}: expected {count} named methods, found {names}")
        cases.extend((suite, method) for method in names)
    return Counter(cases)


def collect(line, seen, bad):
    match = CASE.search(line)
    if match:
        suite, method, alternate_suite, alternate_method, result = match.groups()
        key = (suite or alternate_suite, method or alternate_method)
        if result == "passed":
            seen[key] += 1
        else:
            bad.append((key, result))


def main():
    root = Path(sys.argv[1]).resolve()
    wanted = expected(root)
    env = os.environ.copy()
    env.pop("LOOM_PORTABLE", None)
    cmd = ["xcrun", "swift", "test", "-j", "2", "--filter", r"LoomUITests\.(SearchTests|NativeSnapshotTests)/"]
    print(cmd, flush=True)
    proc = subprocess.Popen(cmd, cwd=root, env=env, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, text=True, errors="replace")
    seen, bad = Counter(), []
    for line in proc.stdout:
        print(line, end="", flush=True)
        collect(line, seen, bad)
    status = proc.wait()
    summary = f"XCTest passes {sum((wanted & seen).values())}/36, swift exit {status}; missing={dict(wanted - seen)}; extra={dict(seen - wanted)}; failed/skipped={bad}"
    print(summary)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as out:
            print(summary, file=out)
    return int(status != 0 or seen != wanted or bool(bad))


if __name__ == "__main__":
    sys.exit(main())
