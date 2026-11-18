#!/usr/bin/env python3
"""Save bounded raw ELF ranges for the adjacent label-helper investigation."""

import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools"))
from ee_probe import Executable


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("start", type=lambda value: int(value, 16))
    parser.add_argument("size", type=lambda value: int(value, 16))
    parser.add_argument("--name", required=True)
    parser.add_argument("--stride", type=int, default=16)
    parser.add_argument("--show", type=int, default=12)
    args = parser.parse_args()
    if not args.name.startswith("grc-label-") or not all(c.isalnum() or c == "-" for c in args.name):
        raise ValueError("Expected a bounded label-evidence name")
    if not 0 < args.size <= 4096 or not 0 < args.stride <= 256:
        raise ValueError("Unbounded raw-range query")
    prior = json.loads((ROOT / "work/scope/consumers/grc-ui-consumers.json").read_text())
    data = (ROOT / prior["cache"]["path"]).read_bytes()
    if hashlib.sha256(data).hexdigest() != prior["source_asset"]["sha256"]:
        raise ValueError("Source ELF cache changed")
    executable = Executable(data)
    offset = executable.offset(args.start, args.size)
    raw = data[offset:offset + args.size]
    record = {"schema_version": 1, "purpose": "source-range-discovery-only",
              "source_image": prior["source_image"], "source_asset": prior["source_asset"],
              "cache": prior["cache"],
              "query": {"command": "raw-range", "start_va": args.start, "size_bytes": args.size},
              "tool_path": str(Path(__file__).relative_to(ROOT)),
              "tool_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
              "results": {"raw_hex": raw.hex(), "sha256": hashlib.sha256(raw).hexdigest()},
              "method_limit": "Query extent is a discovery window, not a proven consumer-table population."}
    path = ROOT / "work/scope/consumers" / f"{args.name}.json"
    encoded = json.dumps(record, ensure_ascii=False, indent=2) + "\n"
    if path.exists() and path.read_text() != encoded:
        raise ValueError("Existing evidence baseline differs")
    if not path.exists():
        path.write_text(encoded)
    print(json.dumps({"record": str(path.relative_to(ROOT)), "size_bytes": len(raw)}))
    for position in range(0, min(len(raw), args.show * args.stride), args.stride):
        row = raw[position:position + args.stride]
        print(f"{args.start + position:08x} {row.hex()} {row!r}")


if __name__ == "__main__":
    main()
