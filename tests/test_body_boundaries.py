"""Reject body-text edits that would cross the proven parser boundaries."""

import copy
import hashlib
import json
from pathlib import Path
import struct
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from body_poc import BODY_SPEC, derive_mapping, encode_message


class VictoryMessageBoundaries(unittest.TestCase):
    def setUp(self):
        self.spec = json.loads(BODY_SPEC.read_text(encoding="utf-8"))

    def test_exact_control_positions_and_shared_character_identity(self):
        mapping = derive_mapping(self.spec)
        data = encode_message(self.spec, mapping)
        self.assertEqual(len(data), 54)
        self.assertEqual(data[28:30], b"\x00\x0d")
        self.assertEqual(data[52:54], b"\xff\xff")
        self.assertEqual(data[0:2], data[14:16])  # Both positions contain 일.
        words = struct.unpack(">27H", data)
        self.assertEqual(words.count(13), 1)
        self.assertEqual(words.count(0xFFFF), 1)
        self.assertEqual(len(mapping), 18)

    def test_layout_growth_and_temporary_capacity_are_rejected(self):
        changed = copy.deepcopy(self.spec)
        changed["message"]["target_lines"][0] += "!"
        with self.assertRaises(ValueError):
            derive_mapping(changed)
        changed = copy.deepcopy(self.spec)
        changed["temporary_mapping"]["allowed_slot_range"] = [272, 274]
        with self.assertRaises(ValueError):
            derive_mapping(changed)

    def test_control_glyph_collision_duplicate_and_unmapped_reject(self):
        original = derive_mapping(self.spec)
        for replacement in (13, 0x200, original["본"]):
            changed = dict(original)
            changed["일"] = replacement
            with self.assertRaises(ValueError):
                encode_message(self.spec, changed)
        changed = dict(original)
        del changed["일"]
        with self.assertRaises(ValueError):
            encode_message(self.spec, changed)

    def test_unknown_source_controls_and_forged_terminator_reject(self):
        for offset, value in ((0, 0xFFFE), (28, 0), (52, 0)):
            changed = copy.deepcopy(self.spec)
            source = bytearray.fromhex(changed["message"]["source_hex"])
            source[offset:offset + 2] = struct.pack(">H", value)
            changed["message"]["source_hex"] = source.hex()
            changed["message"]["source_sha256"] = hashlib.sha256(source).hexdigest()
            with self.assertRaises(ValueError):
                encode_message(changed, derive_mapping(changed))


if __name__ == "__main__":
    unittest.main()
