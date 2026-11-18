import copy
import csv
import io
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from ui_catalog import editable_rows, encode_csv, parse, preserve_authored, reconstruct


class SeparateUIBoundaries(unittest.TestCase):
    def test_original_encoding_comments_quotes_and_blank_records_survive(self):
        original = b'# preface\r\n300,"' + b'\xfa\x40' + b'"\n301,""\r\n'
        original += '302,"ソ<BR>\\\"引用\\\"" #PPP用\n'.encode('cp932')
        baseline = parse(original)
        self.assertEqual(reconstruct(baseline), original)
        self.assertEqual([r['message_key'] for r in baseline['records']], [300, 301, 302])
        self.assertEqual(baseline['records'][0]['source_hex'], 'fa40')
        self.assertEqual(baseline['records'][1]['source_text'], '')
        self.assertEqual(baseline['records'][2]['source_text'], 'ソ<BR>\\"引用\\"')
        self.assertEqual([t['text'] for t in baseline['records'][2]['control_candidates']], ['<BR>', '\\"', '\\"'])

    def test_unexplained_lines_and_duplicate_keys_are_not_silently_skipped(self):
        for original in [b'300,"a"\n300,"b"\n', b'300,"a"\nnot-a-message\n', b'300,"unterminated\n']:
            with self.assertRaises(ValueError):
                parse(original)

    def test_modified_bytes_layout_and_duplicate_record_identity_fail(self):
        baseline = parse(b'300,"original"\r\n')
        changed = copy.deepcopy(baseline)
        changed['records'][0]['source_hex'] = b'modified'.hex()
        with self.assertRaises(ValueError):
            reconstruct(changed)
        changed = copy.deepcopy(baseline)
        changed['layout'][0]['offset'] = 1
        with self.assertRaises(ValueError):
            reconstruct(changed)
        changed = copy.deepcopy(baseline)
        changed['records'].append(changed['records'][0])
        with self.assertRaises(ValueError):
            reconstruct(changed)

    def test_authored_korean_survives_regeneration_and_source_edit_is_rejected(self):
        baseline = parse(b'300,"source<BR>"\n')
        rows = editable_rows(baseline)
        rows[0].update(status='needs_review', target_text='한국어<BR>\n둘째 줄', translator_note='검토 메모')
        regenerated = editable_rows(baseline)
        preserve_authored(regenerated, encode_csv(rows))
        self.assertEqual(regenerated[0]['target_text'], rows[0]['target_text'])
        rows[0]['source_text'] = 'changed'
        with self.assertRaises(ValueError):
            preserve_authored(editable_rows(baseline), encode_csv(rows))


if __name__ == '__main__':
    unittest.main()
