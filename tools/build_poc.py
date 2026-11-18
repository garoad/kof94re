#!/usr/bin/env python3
"""Build a local, non-release Hangul PoC ISO from the immutable source.

All final writes are planned and verified before copying; a complete byte
comparison audits the resulting ISO. Filesystem metadata stays unchanged.
With --body, the identified victory-message data and font are planned
alongside the adopted menu component; all executable instructions stay intact.
Inputs and claim limits are declared in config/menu-poc.json and body-poc.json.
"""

import argparse
from dataclasses import dataclass
import hashlib
from importlib.metadata import version
import io
import json
from pathlib import Path
import sys
import tempfile

from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFont

from disc import ROOT, PROFILE, extent, identity, open_disc, verify
from grc import compress, decompress


SPEC = ROOT / "config/menu-poc.json"


def sha(data):
    return hashlib.sha256(data).hexdigest()


@dataclass(frozen=True)
class ExpectedWrite:
    writer: str
    purpose: str
    offset: int
    allowed_start: int
    allowed_end: int
    expected_sha256: str
    data: bytes

    @property
    def end(self):
        return self.offset + len(self.data)

    def record(self):
        return {
            "writer": self.writer, "purpose": self.purpose,
            "coordinate_system": "cooked-ISO-byte-offset",
            "offset_bytes": self.offset, "size_bytes": len(self.data),
            "allowed_range": [self.allowed_start, self.allowed_end],
            "expected_source_sha256": self.expected_sha256,
            "final_sha256": sha(self.data),
        }


def verify_writes(source, writes):
    ordered = sorted(writes, key=lambda write: write.offset)
    size = source.stat().st_size
    previous_end = 0
    with source.open("rb") as stream:
        for write in ordered:
            if not write.data or not 0 <= write.allowed_start <= write.offset < write.end <= write.allowed_end <= size:
                raise ValueError("A write exceeds its declared source range")
            if write.offset < previous_end:
                raise ValueError("Overlapping final writers")
            stream.seek(write.offset)
            if sha(stream.read(len(write.data))) != write.expected_sha256:
                raise ValueError("Expected source bytes do not match")
            previous_end = write.end
    return ordered


def audit_image(source, target, writes):
    """Compare the complete result with source plus the prior write plan."""
    if source.stat().st_size != target.stat().st_size:
        raise ValueError("Unplanned final image growth or truncation")
    offset = 0
    changed = 0
    output_hash = hashlib.sha256()
    with source.open("rb") as original, target.open("rb") as patched:
        while block := original.read(2 * 1024 * 1024):
            actual = patched.read(len(block))
            expected = bytearray(block)
            for write in writes:
                low = max(offset, write.offset)
                high = min(offset + len(block), write.end)
                if low < high:
                    expected[low - offset:high - offset] = write.data[low - write.offset:high - write.offset]
            if actual != expected:
                raise ValueError(f"Unexplained final bytes in block at {offset:#x}")
            if actual != block:
                changed += sum(left != right for left, right in zip(block, actual))
            output_hash.update(actual)
            offset += len(block)
        if patched.read(1):
            raise ValueError("Unexpected output tail")
    return {"size_bytes": offset, "sha256": output_hash.hexdigest(), "changed_bytes": changed}


def create_image(source, target, writes, validate=None):
    writes = verify_writes(source, writes)
    if target.resolve() == source.resolve() or (target.exists() and target.samefile(source)):
        raise ValueError("The output must never overwrite the source")
    if target.exists():
        raise ValueError("Refusing to overwrite an existing ISO; choose another output directory")
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(dir=target.parent, delete=False) as output:
            temporary = Path(output.name)
            with source.open("rb") as original:
                while block := original.read(2 * 1024 * 1024):
                    output.write(block)
            for write in writes:
                output.seek(write.offset)
                output.write(write.data)
        result = audit_image(source, temporary, writes)
        if validate:
            validate(temporary)
        temporary.replace(target)
        return result
    finally:
        if temporary:
            temporary.unlink(missing_ok=True)


def preview(decoded, asset, path):
    palette_size = asset["palette_bytes"]
    image = Image.frombytes("P", (asset["width"], asset["height"]), decoded[palette_size:])
    image.putpalette([v for index in range(256) for v in decoded[index * 4:index * 4 + 3]])
    image.convert("RGB").save(path)


def render_labels(original, spec, font_path):
    asset = spec["asset"]
    font_spec = spec["font"]
    width, height = asset["width"], asset["height"]
    pixels = original[asset["palette_bytes"]:]
    result = bytearray(pixels)
    clean = bytearray(pixels)
    allowed = bytearray(len(pixels))
    font = ImageFont.truetype(str(font_path), font_spec["pixel_size"], layout_engine=ImageFont.Layout.BASIC)
    with TTFont(font_path) as table:
        cmap = table.getBestCmap()
    texts = [label["target"] for label in spec["labels"]]
    missing = sorted({c for text in texts for c in text if not c.isspace() and ord(c) not in cmap})
    if missing:
        raise ValueError(f"Unmapped Hangul glyphs: {missing}")
    for character in {c for text in texts for c in text if not c.isspace()}:
        if not font.getmask(character).getbbox():
            raise ValueError(f"Required glyph rasterizes empty: {character}")
    label_records = []
    dx, dy = font_spec["shadow_offset"]
    for label in spec["labels"]:
        if label["status"] != "poc-candidate" or not label["target"]:
            raise ValueError("This builder accepts declared PoC candidates only")
        x, y, w, h = label["rect"]
        if not 0 <= x < x + w <= width or not 0 <= y < y + h <= height or dx < 0 or dy < 0:
            raise ValueError("Invalid editable text rectangle")
        box = font.getbbox(label["target"], anchor="lt")
        if box[0] < 0 or box[1] < 0 or box[2] + dx > w or box[3] + dy > h:
            raise ValueError(f"Hangul plus shadow clips: {label['id']}")
        source_region = bytearray()
        for row in range(h):
            start = (y + row) * width + x
            if any(allowed[start:start + w]):
                raise ValueError("Editable text rectangles overlap")
            source_region.extend(pixels[start:start + w])
            result[start:start + w] = bytes(w)
            clean[start:start + w] = bytes(w)
            allowed[start:start + w] = bytes([1]) * w
        mask = Image.new("L", (w, h))
        ImageDraw.Draw(mask).text((0, 0), label["target"], font=font, fill=255, anchor="lt")
        threshold = font_spec["threshold"]
        ink = [(px, py) for py in range(h) for px in range(w) if mask.getpixel((px, py)) >= threshold]
        if not ink:
            raise ValueError(f"Empty translated label: {label['id']}")
        for px, py in ink:
            if px + dx >= w or py + dy >= h:
                raise ValueError(f"Translated shadow clips: {label['id']}")
            index = label["shadow_palette_base"] + py + dy
            if not 0 < index < 256:
                raise ValueError("Shadow palette index exceeds the established palette")
            result[(y + py + dy) * width + x + px + dx] = index
        for px, py in ink:
            index = label["foreground_palette_base"] + py
            if not 0 < index < 256:
                raise ValueError("Foreground palette index exceeds the established palette")
            result[(y + py) * width + x + px] = index
        label_records.append({"id": label["id"], "source": label["source"], "target": label["target"],
                              "rect": label["rect"], "source_region_sha256": sha(source_region),
                              "ink_pixels": len(ink), "ink_bbox": list(box)})
    for index, (before, after) in enumerate(zip(pixels, result)):
        if before != after and not allowed[index]:
            raise ValueError("A protected pixel changed")
    changed = sum(before != after for before, after in zip(pixels, result))
    return original[:asset["palette_bytes"]] + bytes(result), original[:asset["palette_bytes"]] + bytes(clean), {
        "labels": label_records, "changed_pixels": changed,
        "protected_pixels_verified": len(pixels) - sum(allowed), "palette_unchanged": True,
    }


def build(source, font_path, output_dir, include_body=False):
    spec = json.loads(SPEC.read_text(encoding="utf-8"))
    if spec["schema_version"] != 1 or spec["input_policy"] != "development-poc-only" or spec["release_eligible"] is not False:
        raise ValueError("Invalid non-release PoC policy")
    baseline = verify(source, PROFILE)
    asset = spec["asset"]
    wanted_font = {key: spec["font"][key] for key in ("size_bytes", "sha256")}
    if identity(font_path) != wanted_font:
        raise ValueError("The font differs from the reproducible PoC input")
    with open_disc(source) as disc:
        location = extent(disc, asset["iso_path"], baseline["size_bytes"])
        if any(location[key] != asset[key] for key in ("offset_bytes", "size_bytes")):
            raise ValueError("Asset coordinates differ from the supported source")
        buffer = io.BytesIO()
        disc.get_file_from_iso_fp(buffer, iso_path=asset["iso_path"])
        stored = buffer.getvalue()
        udf = io.BytesIO()
        disc.get_file_from_iso_fp(udf, udf_path=asset["udf_path"])
        if udf.getvalue() != stored:
            raise ValueError("The source filesystems disagree about the changed asset")
    if sha(stored) != asset["sha256"]:
        raise ValueError("Source GRC identity differs")
    original = decompress(stored, limit=asset["decoded_bytes"]).data
    if len(original) != asset["decoded_bytes"] or sha(original) != asset["decoded_sha256"]:
        raise ValueError("Decoded source differs from the established asset")
    if original[asset["palette_bytes"]:] != bytes(Image.frombytes("P", (asset["width"], asset["height"]), original[asset["palette_bytes"]:]).tobytes()):
        raise ValueError("Unchanged bitmap round trip failed")
    modified, background, pixel_report = render_labels(original, spec, font_path)
    encoded = compress(modified)
    if len(encoded) > len(stored):
        raise ValueError(f"Compressed PoC exceeds the original slot: {len(encoded)} > {len(stored)}")
    if decompress(encoded, limit=len(modified)).data != modified:
        raise ValueError("Modified compression self round trip failed")
    # The consumer stops at C0; preserve all original bytes beyond the new
    # terminator instead of assigning invented meanings to a padding field.
    replacement = encoded + stored[len(encoded):]
    decoded = decompress(replacement, limit=len(modified), trailing=True)
    if decoded.data != modified or decoded.consumed != len(encoded):
        raise ValueError("Stored replacement has different termination or output")
    write = ExpectedWrite(spec["poc_id"], "Replace three bitmap menu labels inside the existing GRC file extent",
                          asset["offset_bytes"], asset["offset_bytes"], asset["offset_bytes"] + len(stored),
                          sha(stored), replacement)
    writes = [write]
    body_spec = body_report = None
    body_readbacks = []
    if include_body:
        from body_poc import prepare_body
        body_spec, body_writes, body_report, body_readbacks = prepare_body(source, font_path, output_dir)
        writes.extend(ExpectedWrite(**planned) for planned in body_writes)
    writes = verify_writes(source, writes)
    output_dir.mkdir(parents=True, exist_ok=True)
    target = output_dir / ("kof94-menu-victory-hangul-poc.iso" if include_body else "kof94-menu-hangul-poc.iso")
    plan = {"source": baseline, "writes": [planned.record() for planned in writes], "expected_output_size": baseline["size_bytes"]}
    (output_dir / "write-plan.json").write_text(json.dumps(plan, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    preview(original, asset, output_dir / "menu-original.png")
    preview(background, asset, output_dir / "menu-background.png")
    preview(modified, asset, output_dir / "menu-hangul.png")
    (output_dir / "menu-original.decoded.bin").write_bytes(original)
    (output_dir / "menu-hangul.decoded.bin").write_bytes(modified)
    (output_dir / "MENU_01.GRC").write_bytes(replacement)
    def validate_final(candidate):
        with open_disc(candidate) as disc:
            for kwargs in ({"iso_path": asset["iso_path"]}, {"udf_path": asset["udf_path"]}):
                buffer = io.BytesIO()
                disc.get_file_from_iso_fp(buffer, **kwargs)
                if buffer.getvalue() != replacement:
                    raise ValueError("The final filesystem does not expose the planned replacement")
            for body_asset, expected in body_readbacks:
                for kwargs in ({"iso_path": body_asset["iso_path"]}, {"udf_path": body_asset["udf_path"]}):
                    buffer = io.BytesIO()
                    disc.get_file_from_iso_fp(buffer, **kwargs)
                    if buffer.getvalue() != expected:
                        raise ValueError("The final filesystem exposes different victory text or glyph data")
        if identity(source) != {key: baseline[key] for key in ("size_bytes", "sha256")}:
            raise ValueError("The immutable source changed during the build")

    image_report = create_image(source, target, writes, validate_final)
    result = {
        "schema_version": 1, "poc_id": body_spec["poc_id"] if include_body else spec["poc_id"], "input_policy": spec["input_policy"],
        "release_eligible": False, "source": baseline, "spec_sha256": sha(SPEC.read_bytes()),
        "font": wanted_font, "tools": {name: version(name) for name in ("Pillow", "fonttools", "pycdlib")},
        "iso": {"filename": target.name, **image_report}, "writes": [planned.record() for planned in writes],
        "asset": {"stored_bytes": len(replacement), "compressed_stream_bytes": len(encoded),
                  "preserved_after_terminator_bytes": len(stored) - len(encoded),
                  "decoded_bytes": len(modified), "decoded_sha256": sha(modified)},
        "pixel_checks": pixel_report, "filesystem_readback": ["ISO9660", "UDF"],
        "runtime_verification": "required-separately", "claim_limit": body_spec["claim_limit"] if include_body else spec["claim_limit"],
    }
    if include_body:
        from body_poc import BODY_SPEC
        result["component_specs"] = {"config/menu-poc.json": sha(SPEC.read_bytes()),
                                     "config/body-poc.json": sha(BODY_SPEC.read_bytes())}
        result["body"] = body_report
    (output_dir / "build.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--iso", type=Path, required=True)
    parser.add_argument("--font", type=Path, default=ROOT / "local/fonts/NotoSansKR-Bold.otf")
    parser.add_argument("--body", action="store_true", help="Include the identified victory-message and glyph PoC")
    parser.add_argument("--output-dir", type=Path)
    args = parser.parse_args()
    try:
        output_dir = args.output_dir or ROOT / ("build/body-poc" if args.body else "build/poc")
        result = build(args.iso.resolve(strict=True), args.font.resolve(strict=True), output_dir.resolve(), args.body)
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except (OSError, ValueError, KeyError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
