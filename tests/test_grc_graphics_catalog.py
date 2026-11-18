import copy
import csv
import hashlib
from pathlib import Path
import sys
import tempfile
import unittest

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import grc
from graphics_catalog import write_material
from grc_graphics_catalog import (FIELDS, catalog_rows, load_spec, merge_reviews,
                                  parse_stored, verify_asset)


def fingerprint(raw):
    return hashlib.sha256(raw).hexdigest()


def literal_stream(payload, escaped_zero=0):
    # Independent literal encoding; choosing a different escaped zero produces
    # an equally sized valid stream with the same decoded content.
    return b"".join(b"\xc1" + bytes([v]) if i == escaped_zero or v >= 0xC0
                    else bytes([v]) for i, v in enumerate(payload)) + b"\xc0"


def fixture():
    palette = bytearray(1024)
    palette[:12] = bytes([0, 0, 0, 128, 11, 22, 33, 128, 44, 55, 66, 64])
    payload = bytes(palette) + bytes([1, 2, 3, 4, 4, 3, 2, 1])
    stored = literal_stream(payload) + b"\xff\x00"
    spec = {"family_id": "fixture", "format": {
        "format": "paged-linear8", "page_count": 1, "palette_start": 0,
        "palette_bytes": 1024, "pixel_start": 1024, "tile_size": 0,
        "storage_order": "linear", "width": 4, "height": 2,
        "size_bytes": 1032, "tail_bytes": 0}}
    entry = {"file_id": "kof94.disc-file.375", "iso_path": "/DATA/SUB/MENU_01.GRC;1",
             "selector_index": 2, "stored_size_bytes": len(stored),
             "stored_sha256": fingerprint(stored), "decoded_size_bytes": len(payload),
             "decoded_sha256": fingerprint(payload), "stored_tail_bytes": 2,
             "format_state": "independently_verified_linear"}
    return stored, payload, spec, entry


def write_csv(path, rows):
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)


class GRCGraphicsBoundaries(unittest.TestCase):
    def test_compound_roundtrip_preserves_pixels_palette_alpha_and_opaque_stream_tail(self):
        stored, payload, spec, entry = fixture()
        record, material = parse_stored(stored, entry, spec)
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            write_material(output, material)
            self.assertEqual(verify_asset(record, output), payload)
            self.assertEqual((output / record["stored_path"]).read_bytes(), stored)
            with Image.open(output / record["surfaces"][0]["preview_path"]) as image:
                self.assertEqual([image.getpixel((x, 1)) for x in range(4)], [4, 3, 2, 1])
                self.assertEqual(image.getpalette()[3:6], [11, 22, 33])
            self.assertEqual(record["transform"]["unparsed_stored_tail_bytes"], 2)
            self.assertEqual(verify_asset(record, output)[3], 128)

    def test_semantically_identical_reencoding_cannot_replace_original_stored_evidence(self):
        stored, payload, spec, entry = fixture()
        different = literal_stream(payload, escaped_zero=1) + b"\xff\x00"
        self.assertEqual(len(different), len(stored))
        self.assertNotEqual(different, stored)
        self.assertEqual(grc.decompress(different, limit=len(payload), trailing=True).data, payload)
        record, material = parse_stored(stored, entry, spec)
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            write_material(output, material)
            (output / record["stored_path"]).write_bytes(different)
            with self.assertRaisesRegex(ValueError, "original GRC stream"):
                verify_asset(record, output)

    def test_unexplained_tail_and_wrong_decoded_fingerprint_fail_at_collection_boundary(self):
        stored, _, spec, entry = fixture()
        wrong_tail = {**entry, "stored_tail_bytes": 0}
        with self.assertRaisesRegex(ValueError, "terminator"):
            parse_stored(stored, wrong_tail, spec)
        wrong_decoded = {**entry, "decoded_sha256": "0" * 64}
        with self.assertRaisesRegex(ValueError, "decoded source identity"):
            parse_stored(stored, wrong_decoded, spec)

    def test_saved_alpha_and_transform_metadata_are_guarded_independently(self):
        stored, _, spec, entry = fixture()
        record, material = parse_stored(stored, entry, spec)
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            write_material(output, material)
            protected = next(r for r in record["layout"] if r["kind"] == "protected")
            target = output / protected["path"]
            original = target.read_bytes()
            alpha_changed = bytearray(original)
            alpha_changed[3] = 0
            target.write_bytes(alpha_changed)
            with self.assertRaisesRegex(ValueError, "Protected graphics"):
                verify_asset(record, output)
            target.write_bytes(original)
            forged = copy.deepcopy(record)
            forged["transform"]["consumed_bytes"] += 1
            with self.assertRaisesRegex(ValueError, "transform boundary"):
                verify_asset(forged, output)

    def test_csv_separates_stored_and_decoded_identity_and_protects_source_while_retaining_review(self):
        stored, payload, spec, entry = fixture()
        record, _ = parse_stored(stored, entry, spec)
        expected = catalog_rows([record])
        self.assertEqual(expected[0]["decoded_offset"], "1024")
        self.assertEqual(expected[0]["stored_sha256"], fingerprint(stored))
        self.assertEqual(expected[0]["decoded_sha256"], fingerprint(payload))
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "catalog.csv"
            rows = merge_reviews(path, expected)
            rows[0].update(text_review_state="partial", reviewed_text="첫 줄\n둘째 줄")
            write_csv(path, rows)
            self.assertEqual(merge_reviews(path, expected, required=True)[0]["reviewed_text"], "첫 줄\n둘째 줄")
            rows[0]["stored_sha256"] = rows[0]["decoded_sha256"]
            write_csv(path, rows)
            with self.assertRaisesRegex(ValueError, "Protected GRC"):
                merge_reviews(path, expected, required=True)
        self.assertEqual(len(load_spec()["entries"]), 10)


if __name__ == "__main__":
    unittest.main()
