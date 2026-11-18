"""Controlled codec and final-write boundary checks; no game assets in fixtures."""

import hashlib
from pathlib import Path
import random
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from build_poc import ExpectedWrite, audit_image, create_image
from grc import compress, decompress


class GRCBoundaries(unittest.TestCase):
    def test_consumer_tokens_and_overlap(self):
        self.assertEqual(decompress(b"\xc0", limit=0).data, b"")
        self.assertEqual(decompress(b"A\xc5\x01\xc0", limit=6).data, b"AAAAAA")
        self.assertEqual(decompress(b"B\xff\x01\xc0", limit=64).data, b"B" * 64)
        self.assertEqual(decompress(b"X\xc2\x01\xc0", limit=3).data, b"XXX")
        self.assertEqual(decompress(b"\xc1\xc0\xc1\xff\xc0", limit=2).data, b"\xc0\xff")

    def test_maximum_distance(self):
        prefix = bytes(range(255))
        literals = b"".join(bytes([value]) if value < 192 else bytes([193, value]) for value in prefix)
        self.assertEqual(decompress(literals + b"\xc2\xff\xc0", limit=257).data, prefix + b"\x00\x01")

    def test_malformed_and_capacity_are_rejected(self):
        for encoded in (b"", b"A", b"\xc1", b"\xc2", b"A\xc2\x00\xc0", b"A\xc2\x02\xc0"):
            with self.subTest(encoded=encoded), self.assertRaises(ValueError):
                decompress(encoded, limit=100)
        for encoded, limit in ((b"A\xc0", 0), (b"\xc1\xff\xc0", 0), (b"A\xc5\x01\xc0", 5)):
            with self.subTest(encoded=encoded, limit=limit), self.assertRaises(ValueError):
                decompress(encoded, limit=limit)
        with self.assertRaises(ValueError):
            decompress(b"A\xc0padding", limit=1)
        decoded = decompress(b"A\xc0padding", limit=1, trailing=True)
        self.assertEqual((decoded.data, decoded.consumed), (b"A", 2))

    def test_encoder_preserves_full_byte_range_and_boundaries(self):
        randomizer = random.Random(25448)
        fixtures = [b"", bytes(range(256)), b"z" * 4096, bytes(range(256)) * 10,
                    bytes(randomizer.randrange(256) for _ in range(1024))]
        for original in fixtures:
            with self.subTest(length=len(original)):
                encoded = compress(original)
                self.assertEqual(decompress(encoded, limit=len(original)).data, original)
                self.assertEqual(compress(original), encoded)


class FinalWriteBoundaries(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.source = Path(self.temporary.name) / "source.bin"
        self.target = Path(self.temporary.name) / "target.bin"
        self.source.write_bytes(b"0123456789abcdef")

    def write(self, offset=4, data=b"ABCD", allowed=(4, 8), expected=b"4567"):
        return ExpectedWrite("fixture", "bounded replacement", offset, *allowed,
                             hashlib.sha256(expected).hexdigest(), data)

    def test_valid_image_and_source_preservation(self):
        result = create_image(self.source, self.target, [self.write()])
        self.assertEqual(self.target.read_bytes(), b"0123ABCD89abcdef")
        self.assertEqual(self.source.read_bytes(), b"0123456789abcdef")
        self.assertEqual(result["changed_bytes"], 4)

    def test_wrong_source_overlap_and_protected_range_reject_before_write(self):
        for writes in ([self.write(expected=b"wrong")], [self.write(), self.write()],
                       [self.write(allowed=(5, 8))]):
            with self.subTest(writes=writes), self.assertRaises(ValueError):
                create_image(self.source, self.target, writes)
            self.assertFalse(self.target.exists())

    def test_unregistered_difference_growth_and_alias_are_rejected(self):
        create_image(self.source, self.target, [self.write()])
        self.target.write_bytes(b"x123ABCD89abcdef")
        with self.assertRaises(ValueError):
            audit_image(self.source, self.target, [self.write()])
        self.target.write_bytes(b"0123ABCD89abcdefTAIL")
        with self.assertRaises(ValueError):
            audit_image(self.source, self.target, [self.write()])
        with self.assertRaises(ValueError):
            create_image(self.source, self.source, [self.write()])
        self.assertEqual(self.source.read_bytes(), b"0123456789abcdef")

    def test_consumer_validation_failure_leaves_no_final_image(self):
        def reject(_candidate):
            raise ValueError("The final consumer rejects this candidate")
        with self.assertRaises(ValueError):
            create_image(self.source, self.target, [self.write()], reject)
        self.assertFalse(self.target.exists())
        self.assertEqual(self.source.read_bytes(), b"0123456789abcdef")


if __name__ == "__main__":
    unittest.main()
