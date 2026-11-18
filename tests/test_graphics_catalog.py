import copy
import csv
import hashlib
from pathlib import Path
import struct
import sys
import tempfile
import unittest

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from graphics_catalog import (FIELDS, catalog_rows, decode_tiles, encode_tiles,
                              merge_reviews, parse_asset, reconstruct_asset, write_material)


def identity(raw):
    return {'file_id': 'kof94.disc-file.208', 'iso_path': '/DATA/MC/MC00.DAT;1',
            'size_bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}


def fixture():
    palette = bytes(v for i in range(256) for v in (i, 255 - i, i // 2, i % 129))
    raw = palette + b''.join(bytes([i]) * 4 for i in range(6)) + b'TAIL\0\xff!'
    family = {'family_id': 'fixture', 'size_bytes': len(raw), 'format': 'surface-tiles8',
              'tile_size': 2, 'storage_order': 'columns', 'palette_start': 0,
              'palette_bytes': 1024, 'pixel_start': 1024, 'width_cells': 2, 'height_cells': 3, 'tail_bytes': 7}
    return raw, family


class GraphicsBoundaries(unittest.TestCase):
    def test_column_order_matches_independent_coordinates_at_all_tile_corners(self):
        # Source cells run down a column before advancing right.
        raw = b''.join(bytes([cell, cell + 10, cell + 20, cell + 30]) for cell in range(6))
        image = decode_tiles(raw, 4, 6, 2, 'P', 'columns')
        for x, y, cell in [(0, 0, 0), (0, 2, 1), (0, 4, 2), (2, 0, 3), (2, 2, 4), (2, 4, 5)]:
            self.assertEqual([image.getpixel((x, y)), image.getpixel((x + 1, y)),
                              image.getpixel((x, y + 1)), image.getpixel((x + 1, y + 1))],
                             [cell, cell + 10, cell + 20, cell + 30])
        self.assertEqual(encode_tiles(image, 2, 'columns'), raw)

    def test_rgba_rows_preserve_alpha_and_do_not_reuse_the_column_rule(self):
        colors = [(1, 2, 3, 0), (4, 5, 6, 128), (7, 8, 9, 255), (10, 11, 12, 64)]
        raw = b''.join(bytes(c) * 4 for c in colors)
        image = decode_tiles(raw, 4, 4, 2, 'RGBA', 'rows')
        self.assertEqual([image.getpixel(p) for p in [(0, 0), (2, 0), (0, 2), (2, 2)]], colors)
        self.assertEqual(encode_tiles(image, 2, 'rows'), raw)

    def test_linear_pages_preserve_rows_without_a_square_tile_assumption(self):
        raw = bytes(range(15))
        image = decode_tiles(raw, 3, 5, 0, 'P', 'linear')
        self.assertEqual([image.getpixel((x, 4)) for x in range(3)], [12, 13, 14])
        self.assertEqual(encode_tiles(image, 0, 'linear'), raw)
        with self.assertRaises(ValueError):
            decode_tiles(raw, 3, 5, 1, 'P', 'linear')

    def test_multiple_linear_pages_select_distinct_palettes_and_preserve_all_bytes(self):
        palette0 = bytes(v for i in range(256) for v in (i, 0, 0, 128))
        palette1 = bytes(v for i in range(256) for v in (0, i, 0, i % 129))
        raw = palette0 + palette1 + bytes(range(8)) + bytes(range(248, 256))
        family = {'family_id': 'fixture', 'size_bytes': len(raw), 'format': 'paged-linear8',
                  'tile_size': 0, 'storage_order': 'linear', 'palette_start': 0, 'palette_bytes': 1024,
                  'pixel_start': 2048, 'page_count': 2, 'width': 4, 'height': 2, 'tail_bytes': 0}
        record, material = parse_asset(raw, family, identity(raw))
        self.assertEqual([s['file_offset'] for s in record['surfaces']], [2048, 2056])
        self.assertEqual([s['palette_offset'] for s in record['surfaces']], [0, 1024])
        self.assertEqual(material[record['surfaces'][1]['preview_path']].getpixel((3, 1)), 255)
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            write_material(output, material)
            self.assertEqual(reconstruct_asset(record, output), raw)

    def test_truncated_extra_and_non_tile_inputs_fail(self):
        for raw, width, height, tile, mode, order in [
            (b'\0' * 15, 4, 4, 2, 'P', 'rows'),
            (b'\0' * 17, 4, 4, 2, 'P', 'rows'),
            (b'\0' * 12, 3, 4, 2, 'P', 'rows'),
            (b'\0' * 16, 4, 4, 0, 'P', 'rows'),
            (b'\0' * 16, 4, 4, 2, 'P', 'guessed'),
        ]:
            with self.assertRaises(ValueError):
                decode_tiles(raw, width, height, tile, mode, order)

    def test_whole_file_reconstruction_preserves_unknown_tail_and_palette_alpha(self):
        raw, family = fixture()
        record, material = parse_asset(raw, family, identity(raw))
        self.assertEqual(record['layout'][-1]['role'], 'unresolved-tail')
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            write_material(output, material)
            self.assertEqual(reconstruct_asset(record, output), raw)
            tail = output / record['layout'][-1]['path']
            tail.write_bytes(b'changed')
            with self.assertRaisesRegex(ValueError, 'Protected'):
                reconstruct_asset(record, output)

    def test_original_png_pixels_and_palette_are_guarded_independently(self):
        raw, family = fixture()
        record, material = parse_asset(raw, family, identity(raw))
        surface = record['surfaces'][0]
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            write_material(output, material)
            path = output / surface['preview_path']
            with Image.open(path) as image:
                image.load()
                palette = image.getpalette()
                palette[0] ^= 1
                image.putpalette(palette)
                image.save(path)
            with self.assertRaisesRegex(ValueError, 'palette'):
                reconstruct_asset(record, output)
            write_material(output, material)
            with Image.open(path) as image:
                image.load()
                image.putpixel((3, 5), 99)
                image.save(path)
            with self.assertRaisesRegex(ValueError, 'pixels'):
                reconstruct_asset(record, output)

    def test_descriptor_pointer_geometry_and_overlapping_regions_fail(self):
        descriptors = [[0, 2, 3, 0], [1, 1, 1, 6], [2, 1, 1, 7]]
        raw = bytearray(0x7000 + 32)
        struct.pack_into('<3I', raw, 0, 12, 20, 28)
        for index, values in enumerate(descriptors):
            struct.pack_into('<4H', raw, 12 + index * 8, *values)
        family = {'family_id': 'fixture', 'size_bytes': len(raw), 'format': 'descriptor-tiles8',
                  'tile_size': 2, 'storage_order': 'columns', 'palette_start': 0x1000,
                  'palette_bytes': 1024, 'pixel_start': 0x7000, 'descriptors': descriptors, 'tail_bytes': 0}
        record, _ = parse_asset(bytes(raw), family, identity(raw))
        self.assertEqual([s['file_offset'] for s in record['surfaces']], [0x7000, 0x7018, 0x701c])
        moved = bytearray(raw)
        struct.pack_into('<I', moved, 4, 21)
        with self.assertRaisesRegex(ValueError, 'pointer'):
            parse_asset(moved, family, identity(moved))
        changed = bytearray(raw)
        struct.pack_into('<H', changed, 16, 2)
        with self.assertRaisesRegex(ValueError, 'geometry'):
            parse_asset(changed, family, identity(changed))
        overlapping = copy.deepcopy(family)
        overlapping['descriptors'][1][3] = 5
        struct.pack_into('<H', raw, 26, 5)
        with self.assertRaisesRegex(ValueError, 'Overlapping'):
            parse_asset(raw, overlapping, identity(raw))

    def test_review_fields_survive_and_source_edits_or_missing_rows_fail(self):
        raw, family = fixture()
        record, _ = parse_asset(raw, family, identity(raw))
        rows = catalog_rows([record])
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'catalog.csv'
            authored = merge_reviews(path, rows)
            authored[0].update(scope_state='resolved', text_review_state='partial', reviewed_text='はい', review_note='static source')

            def write(entries):
                with path.open('w', encoding='utf-8-sig', newline='') as stream:
                    writer = csv.DictWriter(stream, fieldnames=FIELDS)
                    writer.writeheader()
                    writer.writerows(entries)

            write(authored)
            self.assertEqual(merge_reviews(path, rows)[0]['reviewed_text'], 'はい')
            altered = copy.deepcopy(authored)
            altered[0]['source_size'] = '0'
            write(altered)
            with self.assertRaisesRegex(ValueError, 'Protected'):
                merge_reviews(path, rows)
            write(authored[:1])
            with self.assertRaisesRegex(ValueError, 'removed'):
                merge_reviews(path, rows)


if __name__ == '__main__':
    unittest.main()
