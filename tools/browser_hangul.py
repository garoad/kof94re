#!/usr/bin/env python3
"""Build a bounded, non-release browser-font experiment from immutable source.

Reuse existing glyph extents without changing their lengths, record tables,
ELF instructions, or filesystem metadata. All final ISO differences are
verified against an explicit write plan. Translation inputs are PoC candidates.
"""
import argparse
import hashlib
import io
import json
from pathlib import Path
import re
import sys

sys.dont_write_bytecode = True
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.ttLib import TTFont
import browser_font_codec as codec
from build_poc import ExpectedWrite, audit_image, create_image, verify_writes
from disc import ROOT, PROFILE, extent, identity, open_disc, verify

MEMBERSHIP = ROOT / "work/scope/japanese-scope-2026-11-17/message-membership.json"
FONT_SPEC = ROOT / "config/menu-poc.json"
ELF_SHA = "cb9802829688e123d87ee7a93a17df982dd22a9da15c69708ead6c5dc9ebaecc"
TOKENS = re.compile(r'<[^>]*>|\\[\\"]|%[-+ #0-9.*hlL]*[a-zA-Z]')

def sha(data):
    return hashlib.sha256(data).hexdigest()

def protected(text):
    return TOKENS.findall(text)

def read_asset(disc, path, source_size):
    location = extent(disc, path, source_size)
    out = io.BytesIO()
    disc.get_file_from_iso_fp(out, iso_path=path)
    data = out.getvalue()
    udf_path = {"/NF25_CD.ELF;1": "/nf25_cd.elf", "/NF/MESSAGE.INI;1": "/NF/message.ini",
                "/SYSTEM.CNF;1": "/SYSTEM.CNF"}[path]
    other = io.BytesIO()
    disc.get_file_from_iso_fp(other, udf_path=udf_path)
    if data != other.getvalue():
        raise ValueError(f"ISO/UDF disagreement: {path}")
    return data, location

def outline(font, character):
    glyphs = font.getGlyphSet()
    name = font.getBestCmap().get(ord(character))
    if name is None:
        raise ValueError(f"Missing font character: {character}")
    pen = DecomposingRecordingPen(glyphs)
    glyphs[name].draw(pen)
    # This pinned Noto CFF source has a 1000-unit em and a -120 CJK baseline.
    # Keep one common em transform; never clamp or fit characters individually.
    if font["head"].unitsPerEm != 1000:
        raise ValueError("Font em differs from the pinned transform")
    def point(p):
        q = (round(p[0] * 239 / 1000 + 8), round((p[1] + 120) * 239 / 1000 + 8))
        if not all(0 <= v <= 255 for v in q):
            raise ValueError(f"Glyph leaves the 8-bit coordinate box: {character}")
        return q
    contours = []
    for op, args in pen.value:
        if op == "moveTo":
            contours.append([("M", *point(args[0]))])
        elif op == "lineTo":
            contours[-1].append(("L", *point(args[0])))
        elif op == "curveTo" and len(args) == 3:
            contours[-1].append(("C", *(v for p in args for v in point(p))))
        elif op == "closePath":
            start = contours[-1][0][1:]
            if contours[-1][-1][-2:] != start:
                contours[-1].append(("L", *start))
        else:
            raise ValueError(f"Unsupported pinned font operation: {op}")
    if not contours or any(len(c) < 2 for c in contours):
        raise ValueError(f"Empty required glyph: {character}")
    if any(c[0][1:] != c[-1][-2:] for c in contours):
        raise ValueError(f"Glyph contours must have explicit closing edges: {character}")
    data = codec.encode_outline(contours)
    decoded, _ = codec.decode(data)
    if decoded != contours or len(data) > 512 or codec.cmd_words(contours) > 1024:
        raise ValueError(f"Invalid glyph serialization or buffer overflow: {character}")
    return data, contours

def encode_text(text, mapping, preserved_characters=()):
    result = bytearray()
    for c in text:
        if c in mapping:
            result.extend(bytes.fromhex(mapping[c]["sjis_hex"]))
        elif 0x20 <= ord(c) < 0x7f:
            result.append(ord(c))
        elif c in preserved_characters:
            result.extend(c.encode("cp932"))
        else:
            raise ValueError(f"Unmapped character: {c}")
    return bytes(result)

def plan(source, inputs, font_path, boot_browser=False):
    policy = json.loads(inputs.read_text())
    if policy.get("input_policy") != "development-poc-only" or policy.get("release_eligible") is not False:
        raise ValueError("Only explicit non-release PoC inputs are accepted")
    baseline = verify(source, PROFILE)
    font_spec = json.loads(FONT_SPEC.read_text())["font"]
    if identity(font_path) != {k: font_spec[k] for k in ("size_bytes", "sha256")}:
        raise ValueError("Font differs from the pinned, licensed source")
    membership = json.loads(MEMBERSHIP.read_text())
    records = {r["unit_id"]: r for r in membership["records"]}
    with open_disc(source) as disc:
        elf, elf_location = read_asset(disc, "/NF25_CD.ELF;1", baseline["size_bytes"])
        ini, ini_location = read_asset(disc, "/NF/MESSAGE.INI;1", baseline["size_bytes"])
        cnf, cnf_location = read_asset(disc, "/SYSTEM.CNF;1", baseline["size_bytes"])
    if sha(elf) != ELF_SHA or sha(ini) != membership["original_file"]["sha256"]:
        raise ValueError("Browser source identity differs")
    blob = codec.Blob(elf)
    if blob.nku != 84:
        raise ValueError("Unexpected font table extent")
    chars = sorted({c for u in policy["units"] for c in u["target_text"] if 0xac00 <= ord(c) <= 0xd7a3})
    with TTFont(font_path) as font:
        glyphs = {c: outline(font, c) for c in chars}
    # The first L2 row avoids trail 0x5c entirely. This is a bounded candidate
    # pool, not a distribution-wide unused-cell claim.
    pool = []
    for ten in range(1, 95):
        cell = (48, ten)
        address, capacity = blob.span(*cell)
        code = codec.ku2sj(*cell)
        if code[1] != 0x5c and 2 < capacity <= 512:
            pool.append((capacity, ten, address, code))
    mapping = {}
    modified_elf = bytearray(elf)
    writes = []
    glyph_records = []
    for c in sorted(chars, key=lambda c: (-len(glyphs[c][0]), ord(c))):
        data, contours = glyphs[c]
        choices = [p for p in pool if p[0] >= len(data)]
        if not choices:
            raise ValueError(f"No bounded existing extent fits glyph {c} ({len(data)} bytes)")
        chosen = min(choices)
        pool.remove(chosen)
        capacity, ten, address, code = chosen
        offset = blob.o + address
        padded = data + bytes(capacity - len(data))
        before = elf[offset:offset + capacity]
        modified_elf[offset:offset + capacity] = padded
        mapping[c] = {"ku": 48, "ten": ten, "sjis_hex": code.hex(), "elf_offset": offset,
                      "capacity": capacity, "encoded_bytes": len(data), "command_words": codec.cmd_words(contours),
                      "source_sha256": sha(before), "stream_sha256": sha(padded)}
        writes.append(ExpectedWrite("browser-glyph-" + c, "bounded L2 glyph extent reuse", elf_location["offset_bytes"] + offset,
                                    elf_location["offset_bytes"] + offset, elf_location["offset_bytes"] + offset + capacity, sha(before), padded))
        glyph_records.append({"character": c, "contours": contours, **mapping[c]})
    after_blob = codec.Blob(bytes(modified_elf))
    for ku in range(1, 85):
        for ten in range(1, 95):
            if blob.span(ku, ten) != after_blob.span(ku, ten):
                raise ValueError("A protected record address or length changed")
            if (ku, ten) not in {(v["ku"], v["ten"]) for v in mapping.values()} and blob.stream(ku, ten) != after_blob.stream(ku, ten):
                raise ValueError("An unselected glyph stream changed")
    modified_ini = bytearray(ini)
    selected = set()
    unit_records = []
    for unit in policy["units"]:
        uid = unit["unit_id"]
        if uid in selected:
            raise ValueError("Duplicate translation identity")
        selected.add(uid)
        record = records[uid]
        raw = bytes.fromhex(record["source_hex"])
        if sha(raw) != unit["expected_source_sha256"] or unit["status"] != "poc-candidate":
            raise ValueError("PoC input source or state mismatch")
        offset, size = record["text_offset"], record["text_size"]
        if ini[offset:offset + size] != raw:
            raise ValueError("INI text extent mismatch")
        source_text = raw.decode("cp932")
        target = unit["target_text"]
        if not target.strip():
            raise ValueError("An empty selected translation is not a PoC input")
        unprotected = TOKENS.sub("", target)
        if '"' in unprotected or "\\" in unprotected:
            raise ValueError("A bare quote or backslash would change the INI record grammar")
        if protected(source_text) != protected(target):
            raise ValueError("Protected markup or escape order differs")
        # Keep Roman identifiers, including the console name, byte-identical.
        roman_pattern = r'[A-Za-zＡ-Ｚａ-ｚ][A-Za-zＡ-Ｚａ-ｚ0-9０-９ ]*'
        source_roman = re.findall(roman_pattern, TOKENS.sub("", source_text))
        target_roman = re.findall(roman_pattern, TOKENS.sub("", target))
        if [s.strip() for s in source_roman] != [s.strip() for s in target_roman]:
            raise ValueError("Protected Roman text differs")
        if re.findall(r'[0-9０-９]+', source_text) != re.findall(r'[0-9０-９]+', target):
            raise ValueError("Protected numeric values differ")
        encoded = encode_text(target, mapping, set(source_text))
        if len(encoded) > size:
            raise ValueError(f"Translation overflows its original text extent: {uid}")
        # Spaces stay inside the original quoted string. No delimiter or offset
        # moves; this padding policy is separately inspected on the real parser.
        padded = encoded + b" " * (size - len(encoded))
        modified_ini[offset:offset + size] = padded
        absolute = ini_location["offset_bytes"] + offset
        writes.append(ExpectedWrite(uid, "fixed quoted INI text extent", absolute, absolute, absolute + size, sha(raw), padded))
        unit_records.append({"unit_id": uid, "message_key": record["message_key"], "target_text": target,
                             "source_sha256": sha(raw), "encoded_hex": encoded.hex(), "source_bytes": size,
                             "target_bytes": len(encoded), "padding_spaces": size - len(encoded),
                             "protected_tokens": protected(source_text)})
    if boot_browser:
        before = b"SLPS_254.48"
        if cnf.count(before) != 1:
            raise ValueError("Unexpected boot descriptor")
        offset = cnf.index(before)
        absolute = cnf_location["offset_bytes"] + offset
        writes.append(ExpectedWrite("diagnostic-browser-boot", "explicit route intervention: direct NF25 boot", absolute,
                                    absolute, absolute + len(before), sha(before), b"NF25_CD.ELF"))
    writes = verify_writes(source, writes)
    report = {"schema_version": 1, "input_policy": "development-poc-only", "release_eligible": False,
              "source": {"path": str(source.relative_to(ROOT)), **baseline},
              "inputs": {"path": str(inputs.relative_to(ROOT)), **identity(inputs)},
              "font": {k: font_spec[k] for k in ("name", "version", "sha256", "size_bytes", "license", "source_commit", "source_url")},
              "mapping": mapping, "units": unit_records, "writes": [w.record() for w in writes],
              "protected": {"elf_code_unchanged": True, "all_7896_record_extents_unchanged": True,
                            "all_unselected_glyph_streams_unchanged": True, "INI_file_size_and_record_offsets_unchanged": True},
              "boot_intervention": "SYSTEM.CNF boots NF25 directly; main-game browser reachability unproved" if boot_browser else None,
              "claim_limit": "Bounded browser-font PoC; no complete-corpus demand, distribution collision freedom, final font/layout approval or release readiness."}
    return writes, report, bytes(modified_elf), bytes(modified_ini), glyph_records

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--iso", type=Path, required=True)
    p.add_argument("--inputs", type=Path, required=True)
    p.add_argument("--font", type=Path, default=ROOT / "local/fonts/NotoSansKR-Bold.otf")
    p.add_argument("--output-dir", type=Path, required=True)
    p.add_argument("--boot-browser", action="store_true")
    p.add_argument("--verify", action="store_true")
    args = p.parse_args()
    out = args.output_dir.resolve()
    writes, report, elf, ini, glyphs = plan(args.iso.resolve(), args.inputs.resolve(), args.font.resolve(), args.boot_browser)
    if args.verify:
        saved = json.loads((out / "build-report.json").read_text())
        artifact = saved.pop("artifact")
        if saved != report or audit_image(args.iso.resolve(), out / "browser-poc.iso", writes) != {k: artifact[k] for k in ("size_bytes", "sha256", "changed_bytes")}:
            raise ValueError("Reproducibility/final-write verification failed")
        print(json.dumps({"verified": True, "glyphs": len(glyphs), "units": len(report["units"])}))
        return
    out.mkdir(parents=True, exist_ok=False)
    artifact = create_image(args.iso.resolve(), out / "browser-poc.iso", writes)
    report["artifact"] = {"path": str((out / "browser-poc.iso").relative_to(ROOT)), **artifact}
    for name, data in [("NF25_CD.ELF", elf), ("MESSAGE.INI", ini)]:
        (out / name).write_bytes(data)
    (out / "glyph-outlines.json").write_text(json.dumps(glyphs, ensure_ascii=False, indent=2) + "\n")
    (out / "build-report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({"output": str(out.relative_to(ROOT)), "glyphs": len(glyphs), "units": len(report["units"]), "artifact": artifact}))

if __name__ == "__main__":
    main()
