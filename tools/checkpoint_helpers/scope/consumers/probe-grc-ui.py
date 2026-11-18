#!/usr/bin/env python3
"""Save small byte-UI queries against the already verified source ELF cache."""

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
    parser.add_argument("command", choices=("references", "disasm"))
    parser.add_argument("values", nargs="+")
    parser.add_argument("--name", required=True)
    parser.add_argument("--show", type=int, default=12)
    args = parser.parse_args()
    if not args.name.startswith("grc-ui-") or not all(c.isalnum() or c == "-" for c in args.name):
        raise ValueError("Expected a bounded grc-ui evidence name")
    prior = json.loads((ROOT / "work/scope/consumers/grc-aux-consumers.json").read_text())
    data = (ROOT / prior["cache"]["path"]).read_bytes()
    if hashlib.sha256(data).hexdigest() != prior["source_asset"]["sha256"]:
        raise ValueError("Source ELF cache changed")
    executable = Executable(data)
    values = [int(value, 16) for value in args.values]
    if args.command == "references":
        results = [executable.references(value) for value in values]
    else:
        if len(values) != 2:
            raise ValueError("Disassembly needs exactly two boundaries")
        results = executable.disassemble(*values)
    record = {"schema_version": 1, "purpose": "reference-discovery-only",
              "source_image": prior["source_image"], "source_asset": prior["source_asset"],
              "cache": prior["cache"], "query": {"command": args.command, "values": args.values},
              "tool_sha256": hashlib.sha256((ROOT / "tools/ee_probe.py").read_bytes()).hexdigest(),
              "results": results,
              "method_limit": "File-backed static query; references include data coincidences and do not prove full callers or normal-play reachability."}
    path = ROOT / "work/scope/consumers" / f"{args.name}.json"
    encoded = json.dumps(record, ensure_ascii=False, indent=2) + "\n"
    if path.exists() and path.read_text() != encoded:
        raise ValueError("Existing evidence baseline differs")
    if not path.exists():
        path.write_text(encoded)
    print(json.dumps({"record": str(path.relative_to(ROOT)), "results": len(results)}))
    if args.command == "references":
        for result in results:
            print(json.dumps(result))
    else:
        for line in results[:args.show]:
            print(line)


if __name__ == "__main__":
    main()
