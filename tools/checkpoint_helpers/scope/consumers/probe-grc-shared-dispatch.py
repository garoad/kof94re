#!/usr/bin/env python3
"""Save bounded dispatch evidence without changing the GAUGE_2 checkpoint.

Reference hits are candidates. They do not establish complete dispatch or
normal-play reachability; runtime evidence is recorded separately.
"""

import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT = next(parent for parent in Path(__file__).resolve().parents
            if (parent / "config/source-profile.json").is_file()
            and (parent / "tools/ee_probe.py").is_file())
sys.path.insert(0, str(ROOT / "tools"))
from ee_probe import Executable

BASELINE = "work/scope/consumers/grc-gauge2-consumers.json"
BASELINE_SHA = "cbe17aec5e69752e73884ab02132e3bfe30dc4c8fca80c557e4c3422faa4b8db"
OUTPUT = ROOT / "work/scope/grc-shared-runtime-2026-11-16/elf"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("disasm", "references", "raw-range"))
    parser.add_argument("values", nargs="+", type=lambda value: int(value, 16))
    parser.add_argument("--name", required=True)
    parser.add_argument("--show", type=int, default=0)
    args = parser.parse_args()
    if not args.name or not all(c in "abcdefghijklmnopqrstuvwxyz0123456789-" for c in args.name):
        raise ValueError("Expected a simple evidence name")
    baseline = (ROOT / BASELINE).read_bytes()
    if hashlib.sha256(baseline).hexdigest() != BASELINE_SHA:
        raise ValueError("Preserved source checkpoint changed")
    prior = json.loads(baseline)
    data = (ROOT / prior["cache"]["path"]).read_bytes()
    if hashlib.sha256(data).hexdigest() != prior["source_asset"]["sha256"]:
        raise ValueError("Source ELF cache changed")
    ee = Executable(data)
    if args.command == "references":
        if not 1 <= len(args.values) <= 4:
            raise ValueError("At most four reference targets per query")
        results = [ee.references(value) for value in args.values]
    else:
        if len(args.values) != 2:
            raise ValueError("Expected start and end, or start and size")
        start, second = args.values
        size = second - start if args.command == "disasm" else second
        if not 0 < size <= 2048:
            raise ValueError("Expected a bounded source range of at most 2048 bytes")
        offset = ee.offset(start, size)
        if args.command == "disasm":
            results = ee.disassemble(start, second)
        else:
            raw = data[offset:offset + size]
            results = {"raw_hex": raw.hex(), "sha256": hashlib.sha256(raw).hexdigest()}
    tool = Path(__file__)
    record = {
        "schema_version": 1,
        "purpose": "bounded-shared-buffer-dispatch-discovery",
        "source_image": prior["source_image"],
        "source_asset": prior["source_asset"],
        "cache": prior["cache"],
        "baseline_record": {"path": BASELINE, "sha256": BASELINE_SHA},
        "query": {"command": args.command, "values": args.values},
        "tool_path": str(tool.relative_to(ROOT)),
        "tool_sha256": hashlib.sha256(tool.read_bytes()).hexdigest(),
        "decoder_sha256": hashlib.sha256((ROOT / "tools/ee_probe.py").read_bytes()).hexdigest(),
        "results": results,
        "method_limit": "Fixed file-backed R5900 evidence only; reference candidates may be data or cross register clobbers. No complete call graph or runtime proof.",
    }
    raw = (json.dumps(record, ensure_ascii=False, indent=2) + "\n").encode()
    target = OUTPUT / (args.name + ".json")
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists() and target.read_bytes() != raw:
        raise ValueError("Existing dispatch evidence differs")
    if not target.exists():
        target.write_bytes(raw)
    print(json.dumps({"record": str(target.relative_to(ROOT)),
                      "sha256": hashlib.sha256(raw).hexdigest(), "results": len(results)}))
    if args.command == "disasm":
        for line in results[:max(0, min(args.show, 128))]:
            print(line)


if __name__ == "__main__":
    main()
