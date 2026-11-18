#!/usr/bin/env python3
"""Recheck the fixed-source evidence for the selector-5/9 investigation."""

import hashlib
import json
from pathlib import Path
import struct
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools"))
from ee_probe import Executable
import grc


def read_json(path):
    return json.loads((ROOT / path).read_text())


def sha(path):
    return hashlib.sha256((ROOT / path).read_bytes()).hexdigest()


def memory_candidates(executable, query):
    targets = {int(value, 16): [] for value in query["targets"]}
    opcodes = {int(value, 16) for value in query["opcodes"]}
    for segment in executable.segments:
        high = []
        start = segment["p_offset"]
        for offset in range(start, start + segment["p_filesz"] - 3, 4):
            address = segment["p_vaddr"] + offset - start
            word = struct.unpack_from("<I", executable.data, offset)[0]
            op, rs, rt = word >> 26, (word >> 21) & 31, (word >> 16) & 31
            immediate = word & 65535
            signed = immediate if immediate < 32768 else immediate - 65536
            high = [item for item in high if address - item[0] <= query["lui_window_bytes"]]
            if op == 15:
                high.append((address, rt, immediate << 16))
            elif op in opcodes:
                for prior, register, value in high:
                    target = (value + signed) & 0xFFFFFFFF
                    if register == rs and target in targets:
                        targets[target].append({
                            "lui_va": f"{prior:08x}", "access_va": f"{address:08x}",
                            "opcode": f"{op:02x}",
                            "instruction": executable.disassemble(address, address + 4)[0],
                        })
    return [{"target": f"{address:08x}", "candidates": rows}
            for address, rows in targets.items()]


def main():
    report_path = "work/scope/consumers/grc-menu-special-consumers.json"
    report = read_json(report_path)
    cache_path = report["cache"]["path"]
    assert sha(cache_path) == report["source_asset"]["sha256"], "ELF cache identity"
    executable = Executable((ROOT / cache_path).read_bytes())
    verified = []
    for item in report["evidence"]:
        path = item["path"]
        assert sha(path) == item["sha256"], path
        record = read_json(path)
        assert record["source_asset"] == report["source_asset"], path
        assert record["source_image"] == report["source_image"], path
        query = record.get("query", {})
        if query.get("command") == "disasm":
            actual = executable.disassemble(*(int(v, 16) for v in query["values"]))
        elif query.get("command") == "references":
            actual = [executable.references(int(v, 16)) for v in query["values"]]
        elif record["purpose"] == "memory-reference-discovery-only":
            actual = memory_candidates(executable, query)
        elif record["purpose"] == "dispatch-data-candidate":
            actual = []
            for table in record["results"]:
                words = [{"va": f"{a:08x}", "value": f"{struct.unpack_from('<I', executable.data, executable.offset(a))[0]:08x}"}
                         for a in range(int(table["start"], 16), int(table["end_exclusive"], 16), 4)]
                actual.append({**table, "words": words})
        else:
            raise ValueError(f"Unknown evidence query: {path}")
        assert actual == record["results"], path
        verified.append(path)
    source_checks = []
    for asset in report["assets"]:
        assert sha(asset["cache_path"]) == asset["stored_sha256"], asset["iso_path"]
        stored = (ROOT / asset["cache_path"]).read_bytes()
        decoded = grc.decompress(stored, limit=asset["decoded_size"])
        assert len(stored) == asset["stored_size"]
        assert len(decoded.data) == asset["decoded_size"]
        assert decoded.consumed == len(stored)
        assert hashlib.sha256(decoded.data).hexdigest() == asset["decoded_sha256"]
        source_checks.append(asset["iso_path"])
    for item in report["upstream_evidence"]:
        assert sha(item["path"]) == item["sha256"], item["path"]
    for selector in report["selectors"]:
        start = int(selector["name_entry_va"], 16)
        offset = executable.offset(start, 32)
        assert executable.data[offset:offset + 32].split(b"\0")[0].decode("ascii") == selector["short_name"]
    offset = executable.offset(0x4B66C0, 32)
    assert executable.data[offset:offset + 32].split(b"\0")[0] == b"SUB\\MENU_S.GRC"
    ranges = {item["asset"]: item for item in report["fixed_ranges"]}
    for item in ranges.values():
        assert item["end_exclusive"] - item["start"] == item["decoded_size"]
    assert ranges["MENU_S"]["end_exclusive"] == ranges["MENU_04"]["start"]
    overlap = min(ranges["MENU_04"]["end_exclusive"], ranges["MENU_08"]["end_exclusive"]) - max(ranges["MENU_04"]["start"], ranges["MENU_08"]["start"])
    assert overlap == report["fixed_range_overlap"]["bytes"] == 0x26000
    prior = read_json("work/scope/resume-2026-11-13-grc-menu-validation.json")
    assert sha(prior["source_manifest"]["path"]) == prior["source_manifest"]["sha256"]
    assert sha("work/scope/grc-menu/ocr-candidates.json") == prior["ocr"]["candidate_checkpoint_sha256"]
    for path, expected in prior["tool_baselines"].items():
        assert sha(path) == expected, path
    native_checks = []
    for item in prior["ocr"]["native_evidence"]:
        path = "work/scope/grc-menu/" + item["path"]
        assert sha(path) == item["sha256"], path
        if "mtime_ns" in item:
            assert (ROOT / path).stat().st_mtime_ns == item["mtime_ns"], path
        native_checks.append({"path": path, "sha256": sha(path), "mtime_ns": (ROOT / path).stat().st_mtime_ns})
    output = {
        "schema_version": 1, "record_id": "grc-menu-special-consumer-validation",
        "validated_at": "2026-11-13", "state": "passed",
        "report": {"path": report_path, "sha256": sha(report_path)},
        "checker": {"path": str(Path(__file__).relative_to(ROOT)), "sha256": sha(str(Path(__file__).relative_to(ROOT)))},
        "source_image": report["source_image"], "source_asset": report["source_asset"],
        "replayed_evidence_records": len(verified), "source_streams_redecoded": source_checks,
        "decoded_source_bytes_verified": sum(a["decoded_size"] for a in report["assets"]),
        "range_arithmetic": "passed", "upstream_evidence_identities": "passed",
        "saved_grc_ocr_identity": "passed; unchanged source/candidate/native hashes",
        "native_evidence": native_checks,
        "claim_limit": "Fixed-source static evidence replay and decoded-byte checks; no new runtime observation, full reference proof or text-scope closure.",
    }
    (ROOT / report["validation_record"]).write_text(json.dumps(output, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({"state": "passed", "evidence_records": len(verified), "source_streams": len(source_checks), "decoded_bytes": output["decoded_source_bytes_verified"], "fixed_overlap_bytes": overlap, "saved_ocr": "unchanged"}))


if __name__ == "__main__":
    main()
