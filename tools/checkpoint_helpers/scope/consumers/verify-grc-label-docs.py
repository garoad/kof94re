#!/usr/bin/env python3
"""Check the saved label checkpoint's documents without broadening scope counts."""

import csv
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools"))
import grc_label_catalog as labels


def read(path):
    return json.loads((ROOT / path).read_text())


def sha(path):
    return hashlib.sha256((ROOT / path).read_bytes()).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def main():
    report_path = "work/scope/consumers/grc-label-consumers.json"
    report = read(report_path)
    validation = read(report["validation_record"])
    status = read("docs/scope-status.json")
    text = read("docs/text-map.json")
    graphics = next(s for s in status["steps"] if s["id"] == "graphics-and-containers")
    checkpoint = graphics["grc_label_checkpoint"]
    require(validation["state"] == "passed" and validation["report"]["sha256"] == sha(report_path),
            "Current consumer validation is missing")
    require(checkpoint["record_sha256"] == sha(report_path)
            and checkpoint["validation_sha256"] == sha(report["validation_record"]), "Document checkpoint hashes differ")
    require(checkpoint["source_result"] == report["source_result"], "Document source result differs")
    require(graphics["active_profile"] == checkpoint["profile"] == report["catalog"]["profile"],
            "Active profile differs")
    require(status["next_action"] == graphics["next_action"] == checkpoint["next_action"] == report["next_action"],
            "Resume action differs")
    old = read("work/scope/consumers/grc-ui-consumers.json")
    require(graphics["grc_ui_checkpoint"]["source_result"] == old["source_result"], "Prior byte-UI result changed")
    require(text["population"]["status"] == "unresolved" and text["population"]["value"] is None,
            "Whole-game translation denominator was declared")
    require(text["population"]["resolved_counts"] == {"dialogue_leaf_references": 380,
            "dialogue_physical_strings": 380, "menu_poc_labels": 3}, "Adopted counts changed")
    resources = text["independent_audit"]["resource_counts"]
    require(resources["logical_files"] == 483 and resources["GRC_content_unresolved"] == 52
            and resources["GRC_menu_source_checkpoint"]["scope_rows_unresolved"] == 10
            and resources["DAT_fixed_source_files"] == 190 and resources["DAT_decoded_surfaces"] == 315
            and resources["DAT_unparsed_tail_regions"] == 109, "Preserved population changed")
    current = resources["GRC_label_source_checkpoint"]
    require(current["source_files"] == 1 and current["new_source_files"] == 0
            and current["inspected_source_blocks"] == 40
            and current["name_physical_sequences"] == 26
            and current["name_consumed_bytes_roundtripped"] == 572
            and current["translation_units_added"] == 0 and current["ocr_processed"] is False,
            "New source/count limits differ")
    blocks = read(report["catalog"]["blocks"])
    old_blocks = read("work/scope/grc-ui/blocks.json")
    new_cells = {cell for b in blocks for cell in b["source_cells"]}
    old_cells = {cell for b in old_blocks if b["file_id"] == "kof94.disc-file.387" for cell in b["source_cells"]}
    require((len(new_cells), len(old_cells), len(new_cells | old_cells)) == (167, 20, 187)
            and current["MENU_S2_union_with_prior_numeric_cells"] == 187
            and current["source_cells_outside_union"] == 325, "Source-coordinate union differs")
    with (ROOT / "work/scope/grc-labels/catalog.csv").open() as stream:
        source_rows = list(csv.DictReader(stream))
    with (ROOT / "work/scope/grc-labels/blocks.csv").open() as stream:
        block_rows = list(csv.DictReader(stream))
    require(len(source_rows) == 1 and source_rows[0]["text_review_state"] == "partial"
            and source_rows[0]["scope_state"] == "unresolved", "Source review/scope differs")
    require(len(block_rows) == 40 and all(r["scope_state"] == "unresolved"
            and r["text_review_state"] == "complete" for r in block_rows), "Block review/scope differs")
    candidates = {r["asset_id"]: r for r in text["candidates"]}
    require(candidates["kof94.disc-file.387"]["profile"] == current["profile"]
            and candidates["ui-byte-name-table"]["artifact"] == report["catalog"]["sequences"]
            and candidates["kof94.disc-file.371"]["iso_path"] == "/DATA/SUB/GAUGE_2.GRC;1",
            "Candidate source/provider links differ")
    require(validation["replayed_evidence_records"] == 33
            and validation["evidence_classes"] == {"new": 28, "reused": 5}
            and validation["automated_tests"]["count"] == 61
            and validation["upstream_identity_files_unchanged"] == 152, "Verification result differs")
    for path in [report_path, report["validation_record"], report["partial_visual_review"], report["machine_audit"]]:
        require(path in text["evidence_records"] and (ROOT / path).is_file(), "Evidence link missing")
    readme = (ROOT / "README.md").read_text()
    scope = (ROOT / "docs/whole-game-scope.md").read_text()
    require(all(token in readme for token in ["61개", "33개", "GAUGE_2.GRC"])
            and all(token in scope for token in ["167셀", "187셀", "572바이트", "GAUGE_2.GRC"]),
            "Human-readable checkpoint summary differs")
    document_paths = ["README.md", "docs/whole-game-scope.md", "docs/scope-status.json", "docs/text-map.json"]
    result = {"schema_version": 1, "record_id": "grc-label-document-validation", "validated_at": "2026-11-13",
              "state": "passed", "checker": {"path": str(Path(__file__).relative_to(ROOT)),
                                             "sha256": sha(str(Path(__file__).relative_to(ROOT)))},
              "documents": [{"path": path, "sha256": sha(path)} for path in document_paths],
              "consumer_record": {"path": report_path, "sha256": sha(report_path)},
              "consumer_validation": {"path": report["validation_record"], "sha256": sha(report["validation_record"])},
              "source_cells": {"current_subset": 167, "prior_numeric_subset": 20, "union": 187},
              "source_review": "partial", "block_reviews_complete_within_subset": 40,
              "source_scope_rows_unresolved": 1, "block_scope_rows_unresolved": 40,
              "GRC_content_unresolved": 52, "existing_menu_scope_rows_unresolved": 10,
              "whole_game_translation_units": None, "translation_units_added": 0,
              "automated_tests": 61, "next_action": report["next_action"],
              "claim_limit": "Document/record agreement only; no broader translation, normal-play or lifetime claim."}
    target = ROOT / "work/scope/grc-label-doc-validation.json"
    raw = labels.aux.graphics.json_bytes(result)
    if target.exists():
        require(target.read_bytes() == raw, "Saved document validation differs")
    else:
        labels.aux.graphics.write_atomic(target, raw)
    print(json.dumps({"state": "passed", "documents": len(document_paths),
                      "whole_game_denominator": "unresolved", "GRC_unresolved": 52,
                      "translation_units_added": 0, "current_source_cells": 167, "source_cell_union": 187}))


if __name__ == "__main__":
    main()
