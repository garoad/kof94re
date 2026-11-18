#!/usr/bin/env python3
"""Replay the bounded MENU_S/M_BASE source and static-consumer checkpoint."""

from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import struct
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools"))
from ee_probe import Executable
import grc_aux_catalog as aux


def read_json(path):
    return json.loads((ROOT / path).read_text())


def sha(path):
    return hashlib.sha256((ROOT / path).read_bytes()).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def identity(path, expected):
    require(sha(path) == expected, f"Artifact identity changed: {path}")


def replay_tables(executable, tables):
    actual = []
    for table in tables:
        offset = executable.offset(int(table["start_va"], 16), table["size_bytes"])
        raw = executable.data[offset:offset + table["size_bytes"]]
        require(hashlib.sha256(raw).hexdigest() == table["sha256"], "ELF table range changed")
        if table["encoding"] == "H":
            require(len(raw) % 2 == 0, "Partial u16 table member")
            values = [item[0] for item in struct.iter_unpack("<H", raw)]
        elif table["encoding"] == "strings32":
            require(len(raw) % 32 == 0, "Partial filename slot")
            values = [raw[p:p + 32].split(b"\0")[0].decode("ascii")
                      for p in range(0, len(raw), 32)]
        else:
            raise ValueError("Unknown source-table encoding")
        actual.append({**table, "values": values})
    return actual


def replay_evidence(report, executable):
    verified = []
    require(len(report["evidence"]) == 20, "Static evidence population changed")
    require(Counter(item["class"] for item in report["evidence"]) == {"new": 15, "reused": 5},
            "Static evidence classes changed")
    for item in report["evidence"]:
        identity(item["path"], item["sha256"])
        record = read_json(item["path"])
        require(record["source_asset"] == report["source_asset"], "Evidence ELF source changed")
        require(record["source_image"] == report["source_image"], "Evidence disc source changed")
        query = record.get("query", {})
        if query.get("command") == "disasm":
            actual = executable.disassemble(*(int(v, 16) for v in query["values"]))
        elif query.get("command") == "references":
            actual = [executable.references(int(v, 16)) for v in query["values"]]
        elif record.get("purpose") == "source-table-discovery-only":
            actual = replay_tables(executable, record["results"])
        else:
            raise ValueError(f"Unknown evidence query: {item['path']}")
        require(actual == record["results"], f"Static query replay differs: {item['path']}")
        verified.append(item["path"])
    return verified


def verify_sources(report, executable):
    catalog = report["catalog"]
    for path_key, hash_key in [("profile", "profile_sha256"), ("tool", "tool_sha256"),
                               ("source_manifest", "source_manifest_sha256"), ("report", "report_sha256")]:
        identity(catalog[path_key], catalog[hash_key])
    for path, expected in catalog["artifact_identities"].items():
        identity(path, expected)
    spec = aux.load_spec(ROOT / catalog["profile"])
    source = read_json(catalog["source_manifest"])
    require(source["source_image"] == report["source_image"], "Catalog disc source changed")
    require(source["profile_id"] == spec["profile_id"], "Auxiliary profile ID differs")
    require(source["profile_sha256"] == catalog["profile_sha256"], "Source profile hash differs")
    require(source["tool_sha256"] == catalog["tool_sha256"], "Source tool hash differs")
    for field, path in [("grc_wrapper_sha256", "tools/grc_graphics_catalog.py"),
                        ("codec_sha256", "tools/grc.py"), ("pixel_codec_sha256", "tools/graphics_catalog.py")]:
        identity(path, source[field])
    for guard in spec["consumer_guards"]:
        offset = executable.offset(guard["virtual_address"], guard["size_bytes"])
        raw = executable.data[offset:offset + guard["size_bytes"]]
        require(hashlib.sha256(raw).hexdigest() == guard["sha256"], "Consumer guard differs")
    output = ROOT / Path(catalog["source_manifest"]).parent
    require(len(source["files"]) == len(spec["entries"]) == 2, "Auxiliary source population differs")
    entries = {entry["file_id"]: entry for entry in spec["entries"]}
    blocks, material = [], {}
    for record in source["files"]:
        entry = entries.pop(record["file_id"])
        compiled_va = spec["compiled_file_table"]["virtual_address"] + entry["compiled_index"] * 32
        pointer = struct.unpack_from("<I", executable.data, executable.offset(compiled_va))[0]
        offset = executable.offset(pointer, 128)
        name = executable.data[offset:offset + 128].split(b"\0")[0].decode("ascii")
        require(name.replace("\\", "/") == entry["iso_path"], "Compiled source name differs")
        offset = executable.offset(entry["filename_table_va"] + entry["selector_index"] * 32, 32)
        selected = executable.data[offset:offset + 32].split(b"\0")[0].decode("ascii")
        require("/DATA/" + selected.replace("\\", "/") + ";1" == entry["iso_path"], "Selector name differs")
        actual, items = aux.parse_source((output / record["stored_path"]).read_bytes(), entry,
                                        spec["family_id"], record["stored_source"])
        require(actual == record, "Source layout/transform record differs")
        aux.menu.verify_asset(record, output)
        image = items[record["surfaces"][0]["preview_path"]]
        for definition in spec["blocks"]:
            if definition["file_id"] == record["file_id"]:
                block, pixels = aux.atlas_block(record, image, definition)
                blocks.append(block)
                items[block["preview_path"]] = pixels
        require(not set(material) & set(items), "Overlapping source artifact writers")
        material.update(items)
    require(not entries, "Unverified auxiliary source")
    require(read_json(str(output.relative_to(ROOT) / "blocks.json")) == blocks, "Block source records differ")
    aux.verify_material(output, material)
    source_rows = aux.menu.catalog_rows(source["files"])
    for row in source_rows:
        row["selector_namespace"] = next(r["selector_namespace"] for r in source["files"]
                                          if r["file_id"] == row["file_id"])
    source_rows = aux.merge_csv(output / "catalog.csv", source_rows, aux.FIELDS, "asset_id")
    block_rows = [{**b, "source_cells": json.dumps(b["source_cells"], separators=(",", ":"))} for b in blocks]
    block_rows = aux.merge_csv(output / "blocks.csv", block_rows, aux.BLOCK_FIELDS, "block_id")
    summary = read_json(catalog["report"])
    cells = {cell for block in blocks for cell in block["source_cells"]}
    require(summary == report["source_result"], "Source summary differs from consumer record")
    expected = {"source_files": 2, "source_surfaces": 2, "stored_source_bytes_verified": 243945,
                "decoded_source_bytes_roundtripped": 419840, "atlas_source_cells": 512,
                "inspected_atlas_blocks": len(blocks), "atlas_cells_in_these_blocks": len(cells),
                "source_scope_states": dict(Counter(r["scope_state"] for r in source_rows)),
                "block_scope_states": dict(Counter(r["scope_state"] for r in block_rows)), "ocr_processed": False}
    require(all(summary[k] == value for k, value in expected.items()), "Auxiliary counts differ")
    require((len(blocks), len(cells)) == (15, 72), "Inspected block subset differs")
    read_record = read_json("work/scope/grc-aux/disc-read.json")
    require(read_record["source_image"] == source["source_image"], "Disc-read baseline differs")
    reads = {item["file_id"]: item for item in read_record["files"]}
    require(len(reads) == len(source["files"]), "Disc-read population differs")
    for record in source["files"]:
        read = reads[record["file_id"]]
        stored = record["stored_source"]
        require(all(read[key] == stored[key] for key in ["iso_path", "lba", "offset_bytes", "size_bytes"]),
                "Disc-read extent differs")
        identity(read["stored_path"], read["stored_sha256"])
        require(read["stored_sha256"] == stored["sha256"], "Disc-read stored hash differs")
    return summary, blocks, source_rows, block_rows


def verify_review(report, blocks, source_rows, block_rows):
    review = report["partial_visual_review"]
    identity(review["record"], review["sha256"])
    record = read_json(review["record"])
    require(record["source_manifest_sha256"] == report["catalog"]["source_manifest_sha256"],
            "Visual review source changed")
    identity("work/scope/grc-aux/" + record["contact"]["path"], record["contact"]["sha256"])
    indexed_blocks = {b["block_id"]: b for b in blocks}
    indexed_rows = {r["block_id"]: r for r in block_rows}
    require(len(record["source_block_observations"]) == 2, "Reviewed block population differs")
    for item in record["source_block_observations"]:
        block, row = indexed_blocks[item["block_id"]], indexed_rows[item["block_id"]]
        require(item["source_pixels_sha256"] == block["pixels_sha256"], "Reviewed crop pixels differ")
        require(item["preview_path"] == block["preview_path"], "Reviewed crop location differs")
        require(row["text_review_state"] == "complete" and row["reviewed_text"] == item["candidate_text"],
                "Reviewed block transcription differs")
    require(Counter(r["text_review_state"] for r in source_rows) == {"partial": 2}, "Source review states differ")
    require(Counter(r["text_review_state"] for r in block_rows) == {"complete": 2, "unreviewed": 13},
            "Block review states differ")
    require(record["translation_units_added"] == report["population"]["translation_units_added"] == 0,
            "Translation-unit adoption differs")
    require(record["normal_play_observation"] is False, "Unexpected runtime review claim")


def verify_preserved_checkpoints(report):
    for item in report["upstream_checkpoints"]:
        identity(item["path"], item["sha256"])
    prior = read_json("work/scope/resume-2026-11-13-grc-menu-validation.json")
    identity(prior["source_manifest"]["path"], prior["source_manifest"]["sha256"])
    identity(prior["source_report"]["path"], prior["source_report"]["sha256"])
    identity("work/scope/grc-menu/ocr-candidates.json", prior["ocr"]["candidate_checkpoint_sha256"])
    for path, expected in prior["tool_baselines"].items():
        identity(path, expected)
    native_checks = []
    for item in prior["ocr"]["native_evidence"]:
        path = "work/scope/grc-menu/" + item["path"]
        identity(path, item["sha256"])
        require((ROOT / path).stat().st_mtime_ns == item["mtime_ns"], "Saved OCR batch was rewritten")
        native_checks.append({"path": path, "sha256": sha(path), "mtime_ns": (ROOT / path).stat().st_mtime_ns})
    return native_checks


def main():
    report_path = "work/scope/consumers/grc-aux-consumers.json"
    report = read_json(report_path)
    identity(report["cache"]["path"], report["source_asset"]["sha256"])
    identity(report["probe_tool"]["path"], report["probe_tool"]["sha256"])
    executable = Executable((ROOT / report["cache"]["path"]).read_bytes())
    verified = replay_evidence(report, executable)
    summary, blocks, source_rows, block_rows = verify_sources(report, executable)
    verify_review(report, blocks, source_rows, block_rows)
    native_checks = verify_preserved_checkpoints(report)
    tests = report["automated_tests"]
    identity(tests["log"], tests["log_sha256"])
    identity(tests["new_test_module"], tests["new_test_module_sha256"])
    log = (ROOT / tests["log"]).read_text()
    require(re.search(r"\nRan 49 tests in [^\n]+\n\nOK\s*\Z", log) is not None,
            "Successful 49-test log missing")
    require(tests["count"] == 49 and tests["result"] == "passed", "Automated test record differs")
    base = report["m_base"]
    require(int(base["decoded_end_exclusive_va"], 16) - int(base["decoded_base_va"], 16) == 287744,
            "Background decoded range differs")
    require(report["population"]["GRC_content_consumer_unresolved"] == 52
            and report["population"]["menu_source_scope_rows_unresolved"] == 10, "Scope limit differs")
    checker_path = str(Path(__file__).relative_to(ROOT))
    output = {
        "schema_version": 1, "record_id": "grc-menu-aux-validation", "validated_at": "2026-11-13",
        "state": "passed", "report": {"path": report_path, "sha256": sha(report_path)},
        "checker": {"path": checker_path, "sha256": sha(checker_path)},
        "source_image": report["source_image"], "source_asset": report["source_asset"],
        "replayed_evidence_records": len(verified), "evidence_classes": {"new": 15, "reused": 5},
        "source_summary": summary, "catalog_identity": "passed",
        "cached_stream_decode_and_pixel_reconstruction": "passed; two original streams and 419840 decoded bytes",
        "original_disc_source_verification": "Completed at source checkpoint; disc-read extents/hashes and cached streams rechecked here.",
        "inspected_block_pixels_verified": len(blocks), "covered_atlas_cells": 72,
        "atlas_cells_outside_block_subset": 440, "partial_visual_review_identity": "passed",
        "automated_tests": tests, "range_arithmetic": "passed", "upstream_evidence_identities": "passed",
        "saved_grc_ocr_identity": "passed; unchanged source/candidate/native hashes and native mtime",
        "native_evidence": native_checks, "population": report["population"],
        "claim_limit": "Cached source and static query replay, partial source observations only; full text/state scope, byte-coded sequence callers, source-atlas bindings and normal-play/lifetime coverage remain unresolved.",
    }
    aux.graphics.write_atomic(ROOT / report["validation_record"], aux.graphics.json_bytes(output))
    print(json.dumps({"state": "passed", "evidence_records": len(verified), "source_files": 2,
                      "decoded_bytes": 419840, "source_blocks": len(blocks), "covered_atlas_cells": 72,
                      "automated_tests": tests["count"], "saved_ocr": "unchanged"}))


if __name__ == "__main__":
    main()
