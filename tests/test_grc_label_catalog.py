import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import grc_label_catalog as labels
import grc_ui_catalog as numeric


class NameByteRepresentation(unittest.TestCase):
    def test_alphabet_split_and_punctuation_are_source_cell_selectors(self):
        parsed = labels.consume_sequence(b"APQZ!.\0")
        self.assertEqual([s["first_cell"] for s in parsed["selectors"]], [32, 47, 64, 73, 74, 75])
        self.assertEqual(numeric.encode_sequence(parsed["codes"]), b"APQZ!.\0")

    def test_name_and_numeric_helpers_use_distinct_digit_and_space_layouts(self):
        name = labels.consume_sequence(b"0 9\0")
        number = numeric.consume_sequence(b"0 9\0", 16)
        self.assertEqual(name["selectors"], [{"first_cell": 0, "advance": 16},
                         {"first_cell": None, "advance": 16}, {"first_cell": 9, "advance": 16}])
        self.assertEqual(number["selectors"], [{"first_cell": 256, "advance": 16},
                         {"first_cell": None, "advance": 8}, {"first_cell": 265, "advance": 16}])

    def test_leading_zero_draws_cell_zero_before_next_zero_terminates(self):
        parsed = labels.consume_sequence(bytes([0, 32, 0, 65]))
        self.assertEqual(parsed["codes"], [0, 32])
        self.assertEqual(parsed["consumed_size"], 3)
        self.assertEqual(parsed["raw_hex"], "002000")
        self.assertEqual(parsed["selectors"][0]["first_cell"], 0)

    def test_fixed_field_padding_is_consumed_and_suffix_remains_outside_boundary(self):
        slot = b" HEAVY.D!".ljust(21, b" ") + b"\0"
        parsed = labels.consume_sequence(slot + b"TAIL")
        self.assertEqual(parsed["consumed_size"], 22)
        self.assertEqual(numeric.encode_sequence(parsed["codes"]), slot)
        self.assertEqual(sum(s["advance"] for s in parsed["selectors"]), 336)

    def test_unmapped_bytes_draw_raw_cells_and_unicode_is_not_substituted(self):
        parsed = labels.consume_sequence(bytes([0x40, 0x5B, 0x5D, 0x61, 0xFF, 0]))
        self.assertEqual([s["first_cell"] for s in parsed["selectors"]], [64, 91, 93, 97, 255])
        for code in [-1, 256, True, "한", ord("한")]:
            with self.subTest(code=code), self.assertRaises(ValueError):
                labels.selector(code)

    def test_missing_lookahead_is_rejected_and_coordinates_wrap_as_unsigned_u16(self):
        for raw in [b"", b"\0", b"A", b"A "]:
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                labels.consume_sequence(raw)
        placed = labels.placements([0x41, 0x20, 0x42], 0xFFF8, 0x10001)
        self.assertEqual([p["x"] for p in placed], [0xFFF8, 8, 24])
        self.assertEqual([p["y"] for p in placed], [1, 1, 1])
        self.assertIsNone(placed[1]["first_cell"])


class LabelProfileBoundaries(unittest.TestCase):
    def reject_modified(self, key, value):
        spec = copy.deepcopy(labels.load_spec())
        spec[key] = value
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "spec.json"
            path.write_text(json.dumps(spec))
            with self.assertRaises(ValueError):
                labels.load_spec(path)

    def test_another_atlas_cannot_be_substituted_for_menu_s2(self):
        self.reject_modified("entries", [numeric.load_spec()["entries"][0]])

    def test_name_table_population_cannot_expand_without_new_evidence(self):
        table = copy.deepcopy(labels.load_spec()["sequence_table"])
        table["entries"] = 27
        self.reject_modified("sequence_table", table)


if __name__ == "__main__":
    unittest.main()
