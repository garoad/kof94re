import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import grc_ui_catalog as ui


class ByteUIConsumerBoundaries(unittest.TestCase):
    def test_first_zero_selects_a_cell_and_next_zero_terminates(self):
        parsed = ui.consume_sequence(bytes([0, 2, 0, 4]), 32)
        self.assertEqual(parsed["codes"], [0, 2])
        self.assertEqual(parsed["consumed_size"], 3)
        self.assertEqual([s["first_cell"] for s in parsed["selectors"]], [0, 2])
        self.assertEqual(ui.encode_sequence(parsed["codes"]), bytes([0, 2, 0]))
        self.assertEqual(ui.consume_sequence(bytes([0, 0]), 16)["codes"], [0])

    def test_missing_next_byte_or_terminator_is_not_an_empty_string(self):
        for raw in [b"", b"\0", b"1", b"12"]:
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                ui.consume_sequence(raw, 32)

    def test_two_helpers_select_different_digit_eight_and_nine_cells(self):
        wide = ui.consume_sequence(b"89\0", 32)
        narrow = ui.consume_sequence(b"89\0", 16)
        self.assertEqual([s["first_cell"] for s in wide["selectors"]], [236, 238])
        self.assertEqual([s["first_cell"] for s in narrow["selectors"]], [264, 265])
        self.assertEqual(sum(s["advance"] for s in wide["selectors"]), 64)
        self.assertEqual(sum(s["advance"] for s in narrow["selectors"]), 32)
        self.assertEqual(ui.encode_sequence(wide["codes"]), b"89\0")

    def test_space_advances_without_a_source_cell_and_interior_zero_fails_encoding(self):
        parsed = ui.consume_sequence(b"[ ]\0", 16)
        self.assertEqual(parsed["selectors"], [{"first_cell": 26, "advance": 16},
                         {"first_cell": None, "advance": 8}, {"first_cell": 27, "advance": 16}])
        with self.assertRaises(ValueError):
            ui.encode_sequence([1, 0, 2])


if __name__ == "__main__":
    unittest.main()
