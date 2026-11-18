#!/usr/bin/env python3
"""Small R5900 evidence queries against an ELF read from the verified disc.

Reference searches produce candidates, including data coincidences. They do not
establish an exhaustive call graph, reachability, or safe relocation.
"""

import argparse
import hashlib
import io
import json
from pathlib import Path
import re
import struct
import sys

from elftools.elf.elffile import ELFFile
import rabbitizer

from disc import PROFILE, ROOT, extent, open_disc, verify


class Executable:
    def __init__(self, data):
        self.data = data
        elf = ELFFile(io.BytesIO(data))
        if elf.elfclass != 32 or not elf.little_endian or elf.header.e_machine != "EM_MIPS":
            raise ValueError("Expected a 32-bit little-endian MIPS ELF")
        self.segments = [dict(s.header) for s in elf.iter_segments()
                         if s.header.p_type == "PT_LOAD" and s.header.p_filesz]
        for s in self.segments:
            if s["p_offset"] + s["p_filesz"] > len(data):
                raise ValueError("ELF segment exceeds its file")

    def offset(self, address, size=4):
        candidates = [s["p_offset"] + address - s["p_vaddr"] for s in self.segments
                      if s["p_vaddr"] <= address and address + size <= s["p_vaddr"] + s["p_filesz"]]
        if len(candidates) != 1:
            raise ValueError(f"Address is not uniquely file-backed: {address:08x}")
        return candidates[0]

    def disassemble(self, start, end):
        if start % 4 or end % 4 or end < start:
            raise ValueError("Disassembly boundaries must be ordered and word-aligned")
        lines = []
        for address in range(start, end, 4):
            word = struct.unpack_from("<I", self.data, self.offset(address))[0]
            instruction = rabbitizer.Instruction(word, address, rabbitizer.InstrCategory.R5900)
            lines.append(f"{address:08x} {word:08x} {instruction.disassemble()}")
        return lines

    def references(self, target):
        pointers, calls, branches, pairs = [], [], [], []
        needle = struct.pack("<I", target)
        for segment in self.segments:
            begin, size, base = segment["p_offset"], segment["p_filesz"], segment["p_vaddr"]
            block = self.data[begin:begin + size]
            position = block.find(needle)
            while position >= 0:
                pointers.append(f"{base + position:08x}")
                position = block.find(needle, position + 1)
            high = []
            for position in range(0, len(block) - 3, 4):
                address = base + position
                word = struct.unpack_from("<I", block, position)[0]
                op, rs, rt = word >> 26, (word >> 21) & 31, (word >> 16) & 31
                immediate = word & 0xFFFF
                signed = immediate if immediate < 0x8000 else immediate - 0x10000
                if op in (2, 3) and (((address + 4) & 0xF0000000) | ((word & 0x3FFFFFF) << 2)) == target:
                    calls.append({"address": f"{address:08x}", "kind": "j" if op == 2 else "jal"})
                if op in (1, 4, 5, 6, 7, 20, 21, 22, 23) and address + 4 + signed * 4 == target:
                    branches.append(f"{address:08x}")
                high = [(a, r, v) for a, r, v in high if address - a <= 128]
                if op == 15:
                    high.append((address, rt, immediate << 16))
                elif op in (8, 9, 13, 24, 25):
                    for previous, register, value in high:
                        candidate = (value | immediate) if op == 13 else (value + signed) & 0xFFFFFFFF
                        if register == rs and candidate == target:
                            pairs.append({"high": f"{previous:08x}", "low": f"{address:08x}", "register": rs})
        return {"target": f"{target:08x}", "u32_candidates": pointers,
                "direct_candidates": calls, "branch_candidates": branches, "address_pair_candidates": pairs}

    def strings(self, pattern):
        regex = re.compile(pattern)
        found = []
        for s in self.segments:
            block = self.data[s["p_offset"]:s["p_offset"] + s["p_filesz"]]
            for match in re.finditer(rb"[\x20-\x7e]{4,}", block):
                value = match.group().decode("ascii")
                if regex.search(value):
                    found.append({"address": f"{s['p_vaddr'] + match.start():08x}", "text": value})
        return found


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("references", "disasm", "strings"))
    parser.add_argument("values", nargs="+")
    parser.add_argument("--iso", required=True, type=Path)
    parser.add_argument("--asset", default="/SLPS_254.48;1")
    parser.add_argument("--out", type=Path)
    parser.add_argument("--limit", type=int, default=24)
    args = parser.parse_args()
    try:
        if not 1 <= args.limit <= 200:
            raise ValueError("Output limit must be between 1 and 200")
        source = args.iso.resolve()
        baseline = verify(source, PROFILE)
        with open_disc(source) as disc:
            location = extent(disc, args.asset, baseline["size_bytes"])
            buffer = io.BytesIO()
            disc.get_file_from_iso_fp(buffer, iso_path=args.asset)
        data = buffer.getvalue()
        executable = Executable(data)
        if args.command == "references":
            results = [executable.references(int(v, 16)) for v in args.values]
        elif args.command == "disasm":
            if len(args.values) != 2:
                raise ValueError("disasm requires start and end addresses")
            results = executable.disassemble(*(int(v, 16) for v in args.values))
        else:
            if len(args.values) != 1:
                raise ValueError("strings requires one regular expression")
            results = executable.strings(args.values[0])
        record = {"schema_version": 1, "purpose": "reference-discovery-only",
                  "source_image": baseline,
                  "source_asset": {**location, "sha256": hashlib.sha256(data).hexdigest()},
                  "query": {"command": args.command, "values": args.values},
                  "tool_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                  "method_limit": "Aligned instruction patterns and nearby LUI/immediate pairs may be data coincidences or cross a register clobber. Dynamic consumers and other encodings are not proved absent.",
                  "results": results}
        if args.out:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n")
        if args.command == "references":
            for r in results:
                print(json.dumps({"target": r["target"],
                                  "counts": {k: len(v) for k, v in r.items() if isinstance(v, list)},
                                  "candidates": {k: v[:args.limit] for k, v in r.items() if isinstance(v, list)}}, ensure_ascii=False))
        else:
            for r in results[:args.limit]:
                print(r if isinstance(r, str) else json.dumps(r, ensure_ascii=False))
            print(json.dumps({"total": len(results), "shown": min(args.limit, len(results)),
                              "record": str(args.out.relative_to(ROOT)) if args.out and args.out.is_relative_to(ROOT) else (str(args.out) if args.out else None)}))
    except (ValueError, KeyError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
