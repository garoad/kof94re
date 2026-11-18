"""Synthetic boundary, alias and protected-translation checks; no disc assets."""

import copy
import json
from pathlib import Path
import struct
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from dialogue import (ENCODING, Encoding, csv_rows, encode_csv, extract_tables,
                      parse_string, preserve_authored, sha, unchanged_roundtrip,
                      verify_csv)
from dialogue_audit import annotate_candidates


class DialogueBoundaries(unittest.TestCase):
    def setUp(self):
        self.encoding = Encoding(json.loads(ENCODING.read_bytes()))
        data = bytearray(b"\xa5" * 96)
        data[:16] = struct.pack("<4I", 16, 16, 16, 16)
        data[16:32] = struct.pack("<4I", 32, 32, 34, 0)
        data[32:40] = struct.pack(">4H", 6, 7, 0xFFFE, 0xFFFF)
        self.data = bytes(data)
        self.catalog = {
            "schema_version": 1, "purpose": "adopted-extraction-specification",
            "executable": {"size_bytes": len(data), "sha256": sha(data),
                           "virtual_to_file_delta": 0, "offset_bytes": 4096},
            "roots": [{"id": "fixture", "virtual_address": 0, "pointer_bytes": 4,
                       "byte_order": "little", "selector_count": 4,
                       "pointers": [16] * 4, "sha256": sha(data[:16])}],
            "tables": [{"id": "fixture.ja", "root_id": "fixture", "selector_slots": [0, 1],
                        "virtual_address": 16, "count": 3, "pointer_bytes": 4,
                        "byte_order": "little", "terminal_word": 0, "category": "fixture",
                        "language": "ja", "table_with_terminal_sha256": sha(data[16:32]),
                        "text_region": {"start": 32, "end_exclusive": 44,
                                        "sha256": sha(data[32:44])}}],
            "population": {"count": 3},
        }

    def test_controls_and_terminator_do_not_consume_following_bytes(self):
        raw = struct.pack(">6H", 6, 0, 13, 0xFFFE, 0xFFFF, 0x8181)
        source = parse_string(raw, 0, len(raw), self.encoding)
        self.assertEqual(source["size_bytes"], 10)
        self.assertEqual(source["text"], "ノ　\n[LAYOUT_RESET]")
        self.assertEqual(source["tokens"][3]["arguments"], [])
        self.assertEqual(source["tokens"][3]["policy"], "forbidden")
        self.assertEqual(self.encoding.encode_tokens(source["tokens"]), raw[:10])
        self.assertEqual(self.encoding.encode_code_tokens(source["code_tokens"]), raw[:10])

    def test_unknown_code_out_of_atlas_unaligned_and_unterminated_reject(self):
        for raw, offset, end in ((b"\x81\x81\xff\xff", 0, 4),
                                 (b"\xf0\x20\xff\xff", 0, 4),
                                 (b"\x00\x06\x00\x07", 0, 4),
                                 (b"\x00\x06\xff\xff", 1, 4),
                                 (b"\x00\x06\xff\xff", 0, 3)):
            with self.subTest(raw=raw, offset=offset), self.assertRaises(ValueError):
                parse_string(raw, offset, end, self.encoding)

    def test_source_alias_codes_and_render_flags_are_lossless(self):
        source = parse_string(struct.pack(">4H", 1, 0x74, 0x3FF, 0xFFFF), 0, 8, self.encoding)
        self.assertEqual(source["tokens"][0]["character"], source["tokens"][1]["character"])
        self.assertEqual(source["tokens"][0]["render_flags_or"], 2)
        self.assertEqual(source["tokens"][1]["render_flags_or"], 0)
        self.assertIn("G:0001/F:02", source["markup"])
        self.assertEqual(self.encoding.encode_tokens(source["tokens"]), bytes.fromhex(source["raw_hex"]))
        changed = copy.deepcopy(source["tokens"])
        changed[0]["render_flags_or"] = 0
        with self.assertRaises(ValueError):
            self.encoding.encode_tokens(changed)

    def test_duplicate_pointers_and_shared_tail_remain_separate_references(self):
        baseline = extract_tables(self.data, self.catalog, self.encoding)
        self.assertEqual(len(baseline["references"]), 3)
        self.assertEqual(len(baseline["units"]), 2)
        self.assertEqual(len(baseline["storage_blocks"]), 1)
        self.assertEqual([view["offset_in_block"] for view in baseline["storage_blocks"][0]["views"]], [0, 2])
        serialized = json.loads(json.dumps(baseline, ensure_ascii=False))
        rebuilt, report = unchanged_roundtrip(self.data, serialized, self.encoding)
        self.assertEqual(rebuilt, self.data)
        self.assertEqual(report["parsed_bytes"], 8)
        self.assertEqual(report["protected_bytes"], len(self.data) - 8)

    def test_changed_source_table_count_root_and_pointer_region_reject(self):
        changed_source = bytearray(self.data)
        changed_source[33] = 8
        with self.assertRaises(ValueError):
            extract_tables(bytes(changed_source), self.catalog, self.encoding)
        for edit in ("count", "root", "region", "population"):
            catalog = copy.deepcopy(self.catalog)
            if edit == "count":
                catalog["tables"][0]["count"] = 2
            elif edit == "root":
                catalog["roots"][0]["pointers"][0] = 20
            elif edit == "region":
                catalog["tables"][0]["text_region"]["start"] = 34
            else:
                catalog["population"]["count"] = 2
            with self.subTest(edit=edit), self.assertRaises(ValueError):
                extract_tables(self.data, catalog, self.encoding)

    def test_serialized_source_and_alias_graph_tampering_reject(self):
        original = extract_tables(self.data, self.catalog, self.encoding)
        for edit in ("glyph", "link", "writer", "pointer"):
            baseline = copy.deepcopy(original)
            if edit == "glyph":
                baseline["units"][0]["source"]["tokens"][0]["character"] = "한"
            elif edit == "link":
                baseline["units"][0]["reference_ids"].pop()
            elif edit == "writer":
                baseline["storage_blocks"][0]["views"][1]["offset_in_block"] = 4
            else:
                baseline["references"][0]["unit_id"] = baseline["units"][1]["id"]
            with self.subTest(edit=edit), self.assertRaises(ValueError):
                unchanged_roundtrip(self.data, baseline, self.encoding)

    def test_csv_preserves_authored_korean_newlines_and_rejects_protected_edits(self):
        baseline = extract_tables(self.data, self.catalog, self.encoding)
        rows = csv_rows(baseline, self.catalog)
        authored = copy.deepcopy(rows)
        authored[0].update(status="in_progress", target_text="한글\n대사", translator_note='쉼표, "인용"')
        existing = verify_csv(authored, self.encoding)
        merged = preserve_authored(rows, existing)
        self.assertEqual(merged, authored)
        self.assertEqual(verify_csv(merged, self.encoding), existing)
        for edit in ("source", "missing", "duplicate", "state"):
            changed = copy.deepcopy(authored)
            if edit == "source":
                changed[0]["source_text"] = "다른 원문"
            elif edit == "missing":
                changed.pop()
            elif edit == "duplicate":
                changed.append(copy.deepcopy(changed[0]))
            else:
                changed[0]["status"] = "unknown"
            with self.subTest(edit=edit), self.assertRaises(ValueError):
                preserve_authored(rows, encode_csv(changed))

    def test_audit_retains_a_referenced_alignment_prefix_as_unresolved(self):
        data = bytes.fromhex("000000000006ffff")
        baseline = {"units": [{"id": "fixture", "file_offset": 4,
                               "source": {"size_bytes": 4}}]}
        candidates = [{"virtual_address": 0, "size_bytes": 8,
                       "references": [{"storage_is_source_text": False,
                                       "adopted_reference": False}],
                       "review_status": "unresolved-prose-shaped-candidate"}]
        summary = annotate_candidates(data, baseline, 0, candidates, [], None)
        self.assertEqual(candidates[0]["review_status"], "unresolved-referenced-prefix-candidate")
        self.assertEqual(summary["newly_adopted_dialogue"], 0)
        self.assertEqual(len(baseline["units"]), 1)

    def test_audit_ranking_does_not_exclude_an_unreviewed_text_candidate(self):
        candidate = {"virtual_address": 0, "size_bytes": 4, "references": [],
                     "review_status": "unresolved-prose-shaped-candidate"}
        summary = annotate_candidates(bytes.fromhex("0006ffff"), {"units": []},
                                      0, [candidate], [], None)
        self.assertEqual(candidate["review_status"], "unresolved-prose-shaped-candidate")
        self.assertEqual(summary["prose_candidates"], {"unresolved": 1})
        self.assertEqual(summary["newly_adopted_dialogue"], 0)


if __name__ == "__main__":
    unittest.main()
