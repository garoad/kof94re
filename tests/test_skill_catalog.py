import copy
from pathlib import Path
import struct
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from skill_catalog import extract, parse_stream, reconstruct

ENCODING = {'terminator': 0xFFFF, 'newline': 0xFFFE, 'advance_without_glyph': 0xFFFD}


class CommandStreamBoundaries(unittest.TestCase):
    def test_consumer_termination_precedes_other_data_and_preserves_row_controls(self):
        source = struct.pack('<5H', 96, 0xFFFD, 0xFFFE, 0xFFFF, 0xFFFC)
        stream = parse_stream(source, 0, 100, ENCODING)
        self.assertEqual(stream['end_exclusive'], 8)
        self.assertEqual(stream['rows'][0]['glyph_ids'], [96, 0xFFFD])
        self.assertEqual(stream['rows'][0]['end_control'], 0xFFFE)
        self.assertEqual(stream['rows'][1]['end_control'], 0xFFFF)

    def test_missing_terminator_wrong_byte_order_and_unmapped_codes_fail(self):
        for source in [struct.pack('<H', 96), struct.pack('>2H', 96, 0xFFFF), struct.pack('<2H', 100, 0xFFFF)]:
            with self.assertRaises(ValueError):
                parse_stream(source, 0, 100, ENCODING)

    def test_duplicate_bindings_and_eof_marker_preserve_one_physical_stream(self):
        source = struct.pack('<3I', 12, 12, 18) + struct.pack('<3H', 96, 0xFFFE, 0xFFFF)
        spec = {'table': {'offset': 0, 'rows': 1, 'selectors': 3, 'data_start': 12, 'absent': 0xFFFFFFFF},
                'font_lookup': {'physical_pages': 1, 'glyphs_per_page': 100}, 'encoding': ENCODING}
        baseline = extract(source, spec)
        self.assertEqual(len(baseline['physical_streams']), 1)
        self.assertEqual([b['state'] for b in baseline['bindings']], ['readable-stream', 'readable-stream', 'eof-marker-not-readable'])
        self.assertEqual(reconstruct(baseline), source)
        changed = copy.deepcopy(baseline)
        changed['physical_streams'][0]['rows'][0]['glyph_ids'][0] = 97
        with self.assertRaises(ValueError):
            reconstruct(changed)

    def test_header_and_unaligned_pointer_reads_are_rejected(self):
        spec = {'table': {'offset': 0, 'rows': 1, 'selectors': 1, 'data_start': 4, 'absent': 0xFFFFFFFF},
                'font_lookup': {'physical_pages': 1, 'glyphs_per_page': 100}, 'encoding': ENCODING}
        for pointer in [0, 5, 99]:
            with self.assertRaises(ValueError):
                extract(struct.pack('<I2H', pointer, 96, 0xFFFF), spec)


if __name__ == '__main__':
    unittest.main()
