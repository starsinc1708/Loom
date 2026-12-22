import hashlib
import json
import math
import struct
import sys
from pathlib import Path

directory, backend, base, head, config = sys.argv[1:]
directory = Path(directory)
shas = {"base": base, "head": head}
selected = {"theme-switch", "window-resize"}
arena = json.loads((directory / "duel.json").read_text())
raw = {side: json.loads((directory / f"{side}.json").read_text()) for side in shas}
layout = {name for name, spec in json.loads(Path(config).read_text())["benches"].items() if spec["kind"] == "layout"}
frames = (60, 120, 180, 240)
expected_images = {f"{name}-{frame}-{period}.png" for name in selected for frame in frames for period in ("day", "night")}


def check(condition, message):
    if not condition:
        raise SystemExit(message)


def positive(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and value > 0


check(backend in ("ca", "gpui") and arena["platform"] == "macos-" + backend and arena["repository"] == "TelegramMessenger/Loom", "wrong native arena")
check(not arena["worse"] and not arena["gates"], f"arena reports a regression or gate: {arena['worse']} / {arena['gates']}")
for side, report in raw.items():
    check(report["commit"] == arena[side] == shas[side] and report["platform"] == arena["platform"] and report["repository"] == arena["repository"], f"{side}: wrong source or platform")
    check(set(report["benches"]) == selected, f"{side}: missing or extra bench")
    for name, bench in report["benches"].items():
        check(not bench["failed"] and bench.get("busy") is False, f"{side}/{name}: failed or busy")
        for track, key in (("time", "batches"), ("time", "p95"), ("instructions", "batches")):
            batches = bench["tracks"][track][key]
            check(len(batches) >= 2 and all(len(batch) >= 3 and all(positive(x) for x in batch) for batch in batches), f"{side}/{name}/{track}/{key}: insufficient observations")
check(all(raw["base"]["machine"][key] == raw["head"]["machine"][key] for key in ("model", "system", "cores")), "different machines")

manifest = {}
for take in ("base", "head", "head-2", "base-2"):
    shots = {}
    for name in sorted(expected_images):
        data = (directory / take / name).read_bytes()
        check(len(data) > 33 and data[:8] == b"\x89PNG\r\n\x1a\n" and data[12:16] == b"IHDR" and all(struct.unpack(">II", data[16:24])), f"{take}/{name}: not a nonempty PNG")
        shots[name] = hashlib.sha256(data).hexdigest()
    manifest[take] = shots
(directory / "snapshot-hashes.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
pictures = arena["pictures"]
check(pictures and pictures["compared"] == len(expected_images) and not pictures["missing"] and not pictures["changed"], "unmatched, missing, or changed snapshots in arena")
for name in expected_images:
    base_hashes = {manifest[take][name] for take in ("base", "base-2")}
    head_hashes = {manifest[take][name] for take in ("head", "head-2")}
    check(len(base_hashes) == 1 and base_hashes == head_hashes, f"{name}: snapshots not reproducible across all initial takes; hosted comparison is inconclusive")

pairs = set()
controls = set()
for row in arena["rows"]:
    if row["track"] not in ("time", "instructions"):
        continue
    check(positive(row["before"]["median"]) and positive(row["after"]["median"]) and row["result"] in ("win", "once", "same"), f"unusable or regressed track: {row}")
    if row["other"]:
        check(row["track"] == "instructions" and row["bench"] not in controls, "unexpected or repeated control result")
        controls.add(row["bench"])
        continue
    pair = row["bench"], row["track"]
    check(pair not in pairs, f"duplicate row: {pair}")
    pairs.add(pair)
    print(*pair, "before", row["before"], "after", row["after"], "noise", row["noise"], row["result"])
    check(0 <= row["noise"] <= (0.10 if row["track"] == "time" else 0.05), "hosted measurements too noisy (local confidence guard, not an arena rule)")
check(pairs == {(name, track) for name in selected for track in ("time", "instructions")}, "incomplete selected results")
check(controls == layout - selected, f"incomplete other-layout instruction controls: {sorted((layout - selected) ^ controls)}")
print("No measured regression on this specific runner;", len(controls), "instruction controls;", len(expected_images), "snapshot names, each on four passes. Not an official reference-machine result or points claim.")
