import copy
import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import graphics_catalog as graphics
import grc
import grc_aux_catalog as aux
import grc_graphics_catalog as menu


class GrcAuxCatalogTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.palette = bytes(value for i in range(256) for value in (i, i ^ 0x5A, 255 - i, 128))
        cls.cells = b"".join(bytes((cell + y * 17 + x) % 256 for y in range(16) for x in range(16))
                             for cell in range(512))
        cls.decoded = cls.palette + cls.cells
        cls.stored = grc.compress(cls.decoded)
        cls.entry = copy.deepcopy(aux.load_spec()["entries"][0])
        cls.entry.update(stored_size_bytes=len(cls.stored), stored_sha256=graphics.sha(cls.stored),
                         decoded_sha256=graphics.sha(cls.decoded))

    def parsed(self):
        return aux.parse_source(self.stored, self.entry)

    def test_source_tiles_follow_sixteen_cell_row_stride(self):
        record, material = self.parsed()
        surface = record["surfaces"][0]
        image = material[surface["preview_path"]]
        self.assertEqual(image.size, (256, 512))
        self.assertEqual(image.getpixel((16, 0)), 1)
        self.assertEqual(image.getpixel((0, 16)), 16)
        self.assertEqual(image.getpixel((240, 16)), 31)
        self.assertEqual(image.getpixel((255, 511)), (511 + 15 * 17 + 15) % 256)
        self.assertEqual(graphics.encode_tiles(image, 16, "rows"), self.cells)

    def test_block_reads_a_strided_cell_rectangle(self):
        record, material = self.parsed()
        image = material[record["surfaces"][0]["preview_path"]]
        definition = {"block_id": "binding-icon", "file_id": record["file_id"],
                      "first_cell": 384, "width": 32, "height": 32}
        block, pixels = aux.atlas_block(record, image, definition)
        self.assertEqual(block["source_cells"], [384, 385, 400, 401])
        self.assertEqual([s["decoded_offset"] for s in block["source_spans"]],
                         [1024 + cell * 256 for cell in [384, 385, 400, 401]])
        self.assertEqual(pixels.getpixel((0, 16)), 400 % 256)
        self.assertEqual(pixels.getpixel((16, 0)), 385 % 256)

    def test_block_rejects_partial_or_outside_cells(self):
        for first, width, height in [(511, 32, 16), (496, 16, 32), (0, 17, 16), (-1, 16, 16)]:
            with self.subTest(first=first, width=width, height=height), self.assertRaises(ValueError):
                aux.block_cells({"first_cell": first, "width": width, "height": height})

    def test_changed_block_is_rejected_even_when_full_source_is_intact(self):
        record, material = self.parsed()
        image = material[record["surfaces"][0]["preview_path"]]
        definition = {"block_id": "selection-piece", "file_id": record["file_id"],
                      "first_cell": 480, "width": 32, "height": 32}
        block, pixels = aux.atlas_block(record, image, definition)
        material[block["preview_path"]] = pixels
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp)
            graphics.write_material(output, material)
            self.assertEqual(menu.verify_asset(record, output), self.decoded)
            path = output / block["preview_path"]
            with Image.open(path) as existing:
                changed = existing.copy()
            changed.putpixel((0, 0), (changed.getpixel((0, 0)) + 1) % 256)
            changed.save(path)
            with self.assertRaises(ValueError):
                aux.verify_material(output, material)


if __name__ == "__main__":
    unittest.main()
