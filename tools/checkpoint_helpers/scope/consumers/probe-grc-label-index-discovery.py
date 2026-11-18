#!/usr/bin/env python3
"""Find byte-memory operand candidates for the label caller's index slot."""

import hashlib
import json
from pathlib import Path
import struct
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools"))
from ee_probe import Executable


def candidates(executable):
    found = []
    for segment in executable.segments:
        if not segment["p_flags"] & 1:
            continue
        begin, size, base = segment["p_offset"], segment["p_filesz"], segment["p_vaddr"]
        for position in range(0, size - 3, 4):
            word = struct.unpack_from("<I", executable.data, begin + position)[0]
            op, rs = word >> 26, (word >> 21) & 31
            if op not in (32, 36, 40) or word & 0xFFFF != 0xF510:
                continue
            highs = []
            for previous in range(max(0, position - 128), position, 4):
                high = struct.unpack_from("<I", executable.data, begin + previous)[0]
                if high >> 26 == 15 and (high >> 16) & 31 == rs and high & 0xFFFF == 0xB3:
                    highs.append(f"{base + previous:08x}")
            found.append({"address": f"{base + position:08x}",
                          "instruction": executable.disassemble(base + position, base + position + 4)[0],
                          "high_candidates": highs})
    return found


def main():
    prior = json.loads((ROOT / "work/scope/consumers/grc-ui-consumers.json").read_text())
    data = (ROOT / prior["cache"]["path"]).read_bytes()
    if hashlib.sha256(data).hexdigest() != prior["source_asset"]["sha256"]:
        raise ValueError("Source ELF cache changed")
    results = candidates(Executable(data))
    record = {"schema_version": 1, "purpose": "memory-operand-discovery-only",
              "source_image": prior["source_image"], "source_asset": prior["source_asset"],
              "cache": prior["cache"],
              "query": {"command": "byte-memory-operands", "immediate": 0xF510,
                        "opcodes": [32, 36, 40], "high_immediate": 0xB3, "window_bytes": 128},
              "tool_path": str(Path(__file__).relative_to(ROOT)),
              "tool_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
              "results": results,
              "method_limit": "Executable-segment operand candidates only; preceding LUI candidates ignore clobbers, aliases and reachability. Inspect contexts before adopting a slot binding."}
    path = ROOT / "work/scope/consumers/grc-label-index-operands.json"
    encoded = json.dumps(record, ensure_ascii=False, indent=2) + "\n"
    if path.exists() and path.read_text() != encoded:
        raise ValueError("Existing discovery baseline differs")
    if not path.exists():
        path.write_text(encoded)
    print(json.dumps({"record": str(path.relative_to(ROOT)), "candidates": len(results)}))
    for row in results[:20]:
        print(row["instruction"], "high:", ",".join(row["high_candidates"]))


if __name__ == "__main__":
    main()
