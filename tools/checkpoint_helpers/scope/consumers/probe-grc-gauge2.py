#!/usr/bin/env python3
"""Save bounded GAUGE_2 evidence from the hash-checked source ELF cache.

Static discovery only; reference candidates do not establish full writers,
normal-play reachability, or the lifetime of the shared destination.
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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("disasm", "references", "raw-range"))
    parser.add_argument("values", nargs="+", type=lambda v: int(v, 16))
    parser.add_argument("--name", required=True)
    parser.add_argument("--show", type=int, default=0)
    args = parser.parse_args()
    if not args.name or not all(c.isalnum() or c == "-" for c in args.name):
        raise ValueError("Expected a simple evidence name")
    prior_path = ROOT / "work/scope/consumers/grc-label-consumers.json"
    prior = json.loads(prior_path.read_text())
    data = (ROOT / prior["cache"]["path"]).read_bytes()
    if hashlib.sha256(data).hexdigest() != prior["source_asset"]["sha256"]:
        raise ValueError("Source ELF cache changed")
    ee = Executable(data)
    if args.command == "references":
        if not 1 <= len(args.values) <= 4:
            raise ValueError("At most four reference targets per query")
        results = [ee.references(v) for v in args.values]
    else:
        if len(args.values) != 2:
            raise ValueError("Expected start and end, or start and size")
        start, second = args.values
        size = second - start if args.command == "disasm" else second
        if not 0 < size <= 4096:
            raise ValueError("Expected a bounded source range")
        offset = ee.offset(start, size)
        if args.command == "disasm":
            results = ee.disassemble(start, second)
        else:
            raw = data[offset:offset + size]
            results = {"raw_hex": raw.hex(), "sha256": hashlib.sha256(raw).hexdigest()}
    tool = Path(__file__)
    record = {
        "schema_version": 1, "purpose": "bounded-source-discovery-only",
        "source_image": prior["source_image"], "source_asset": prior["source_asset"],
        "cache": prior["cache"],
        "baseline_record": {"path": str(prior_path.relative_to(ROOT)),
                            "sha256": hashlib.sha256(prior_path.read_bytes()).hexdigest()},
        "query": {"command": args.command, "values": args.values},
        "tool_path": str(tool.relative_to(ROOT)),
        "tool_sha256": hashlib.sha256(tool.read_bytes()).hexdigest(),
        "decoder_sha256": hashlib.sha256((ROOT / "tools/ee_probe.py").read_bytes()).hexdigest(),
        "results": results,
        "method_limit": "Fixed, file-backed R5900 ranges. Reference candidates may cross clobbers or be data; no full call graph, CPU/GS run, or normal-play proof."
    }
    target = ROOT / "work/scope/grc-gauge2/elf" / f"{args.name}.json"
    raw = (json.dumps(record, ensure_ascii=False, indent=2) + "\n").encode()
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists() and target.read_bytes() != raw:
        raise ValueError("Existing evidence baseline differs")
    if not target.exists():
        target.write_bytes(raw)
    print(json.dumps({"record": str(target.relative_to(ROOT)),
                      "sha256": hashlib.sha256(raw).hexdigest(),
                      "results": len(results)}))
    if args.command == "disasm":
        for row in results[:max(0, min(args.show, 200))]:
            print(row)


if __name__ == "__main__":
    main()
