#!/usr/bin/env python3
"""Build a native-font-preserving, non-release Korean browser experiment.

Consume adopted, hashed hook and relocation specifications. Preserve the entire
original font blob, place private streams in a separate ELF load segment, and
track every final ISO write against the immutable source.
"""
import argparse
import json
import struct
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True
from fontTools.ttLib import TTFont
from browser_full import sha, read, checked_input, module
from browser_hangul import outline, read_asset, ELF_SHA, FONT_SPEC
import browser_font_codec as codec
from build_poc import ExpectedWrite, audit_image, create_image, verify_writes
from disc import ROOT, PROFILE, identity, verify, open_disc


def compose_elf(original, bank, design, storage):
    """One writer per original-range replacement and one explicit append."""
    writes = []

    def replace(offset, before, after, purpose):
        if original[offset:offset + len(before)] != before or len(before) != len(after):
            raise ValueError("ELF component preimage or fixed-range length mismatch")
        writes.append((offset, before, after, purpose))

    for patch in design["patches"]:
        replace(int(patch["file_offset"], 16), bytes.fromhex(patch["expected_source_hex"]), bytes.fromhex(patch["patched_hex"]), "private-font-" + patch["va"])
    replace(44, struct.pack("<H", 1), struct.pack("<H", 2), "second-program-header-count")
    ph = struct.pack("<8I", 1, 0x496000, 0x157c000, 0x157c000, 0x8000, 0x8000, 5, 0x1000)
    replace(0x54, bytes(32), ph, "second-PT_LOAD-in-header-padding")
    heap_patches = [p for p in storage["expected_write_candidates"] if p.get("vaddr") in (0x100304, 0x4a4250)]
    if len(heap_patches) != 2:
        raise ValueError("Missing adopted heap-start component writes")
    for patch in heap_patches:
        replace(patch["file_offset"], bytes.fromhex(patch["source_hex"]), bytes.fromhex(patch["target_hex"]), patch["purpose"])
    ordered = sorted(writes)
    if any(a[0] + len(a[1]) > b[0] for a, b in zip(ordered, ordered[1:])):
        raise ValueError("Overlapping ELF component writers")
    if len(original) != 0x4957b8 or len(bank) != 0x8000:
        raise ValueError("Unsupported source ELF or bank length")
    result = bytearray(original)
    for offset, _, after, _ in ordered:
        result[offset:offset + len(after)] = after
    result.extend(bytes(0x496000 - len(original)) + bank)
    expected = bytearray(original)
    for offset, _, after, _ in ordered:
        expected[offset:offset + len(after)] = after
    expected.extend(bytes(0x496000 - len(original)) + bank)
    if result != expected or len(result) != 0x49e000:
        raise ValueError("Unexplained ELF growth or component diff")
    first = struct.unpack_from("<8I", result, 0x34)
    second = struct.unpack_from("<8I", result, 0x54)
    if first != struct.unpack_from("<8I", original, 0x34) or first[2] + first[5] != 0x157bb94 or first[2] + first[5] > second[2]:
        raise ValueError("Original segment/BSS changed or load segments overlap")
    if struct.unpack_from("<I", result, 28)[0] != 0x34:
        raise ValueError("Program header table moved outside original loader header")
    blob = codec.Blob(original)
    if result[blob.o:blob.o + blob.used_end()] != original[blob.o:blob.o + blob.used_end()]:
        raise ValueError("Original font header, tables or streams changed")
    report = [{"coordinate_system": "ELF-file-byte-offset", "offset": o, "size": len(b), "expected_source_sha256": sha(b), "final_sha256": sha(a), "purpose": p} for o, b, a, p in ordered]
    report.append({"coordinate_system": "ELF-file-byte-offset", "offset": len(original), "size": len(result) - len(original), "source_condition": "explicit EOF append", "final_sha256": sha(result[len(original):]), "purpose": "alignment zeros and private PT_LOAD bank"})
    return bytes(result), report


def plan(source, inputs, font_path):
    policy = read(inputs)
    if policy["input_policy"] != "development-poc-only" or policy["release_eligible"] is not False:
        raise ValueError("Private bank remains an explicit development experiment")
    for record in policy["dependencies"]:
        checked_input(record)
    draft_policy = read(checked_input(policy["full_draft_policy"]))
    for record in draft_policy["dependencies"]:
        checked_input(record)
    baseline = verify(source, PROFILE)
    font_spec = read(FONT_SPEC)["font"]
    if identity(font_path) != {k: font_spec[k] for k in ("size_bytes", "sha256")}:
        raise ValueError("Font differs from pinned licensed source")
    draft = read(checked_input(draft_policy["translation_projection"]))
    entries = draft["entries"]
    if len(entries) != 493 or len({e["unit_id"] for e in entries}) != 493 or draft["distribution_eligible"] is not False or draft["product_build_input"] is not False:
        raise ValueError("Frozen development translation population differs")
    subprocess.run([sys.executable, "-B", "-I", str(checked_input(draft_policy["draft_verifier"])), "--verify"], check=True, stdout=subprocess.DEVNULL, timeout=120)
    with open_disc(source) as disc:
        original, elf_loc = read_asset(disc, "/NF25_CD.ELF;1", baseline["size_bytes"])
        old_ini, ini_loc = read_asset(disc, "/NF/MESSAGE.INI;1", baseline["size_bytes"])
    if sha(original) != ELF_SHA or sha(old_ini) != draft["source_asset"]["sha256"]:
        raise ValueError("Browser source assets differ")
    design = read(checked_input(policy["hook_design"]))
    storage = read(checked_input(policy["storage_spec"]))
    bank = checked_input(policy["bank"]).read_bytes()
    mapping_rows = read(checked_input(policy["mapping"]))
    chars = {c for e in entries for c in e["authored_translation"] if 0xAC00 <= ord(c) <= 0xD7A3 or c == "·"}
    if len(mapping_rows) != 316 or {m["character"] for m in mapping_rows} != chars:
        raise ValueError("Private mapping differs from complete glyph demand")
    if sha(bank) != design["bank"]["sha256"]:
        raise ValueError("Private bank differs from independently verified design")
    blob = codec.Blob(original)
    mapping, glyphs, regenerated = {}, [], bytearray()
    command_oracle = module(checked_input(draft_policy["command_oracle"]), "private_bank_command_oracle")
    with TTFont(font_path) as font:
        for row in mapping_rows:
            char = row["character"]
            cell = row["ku"], row["ten"]
            jis = ((cell[0] + 32) << 8) | (cell[1] + 32)
            if row["jis"] != jis or row["normalized_index"] != (jis - 0x2121) & 0xffff:
                raise ValueError("Private code and normalized index disagree")
            before = blob.stream(*cell)
            if blob.span(*cell)[1] != 2 or sha(before) != row["source_original_stream_sha256"]:
                raise ValueError("Private code's original end-only stream differs")
            if not 1 <= cell[0] <= 84 or codec.ku2sj(*cell).hex() != row["sjis_hex"] or codec.ku2sj(*cell)[1] == 0x5c:
                raise ValueError("Private code outside adopted encoding policy")
            try:
                bytes.fromhex(row["sjis_hex"]).decode("cp932", "strict")
            except UnicodeDecodeError:
                pass
            else:
                raise ValueError("Private assignment collides with a defined native character")
            data, contours = outline(font, char)
            if len(data) != row["length"] or sha(data) != row["stream_sha256"] or row["stream_offset"] != len(regenerated):
                raise ValueError("Current generated outlines differ from bank specification")
            _, commands, _ = command_oracle.run_stream(original, data)
            if commands != command_oracle.outline_to_words(contours):
                raise ValueError("Original glyph-command generator disagrees with generated outline")
            regenerated.extend(data)
            mapping[char] = {"ku": cell[0], "ten": cell[1], "sjis_hex": row["sjis_hex"]}
            glyphs.append({**row, "contours": contours})
    if bank[0x1000:0x1000 + len(regenerated)] != regenerated or any(bank[0x1000 + len(regenerated):]):
        raise ValueError("Bank stream payload/padding differs")
    table = sorted(mapping_rows, key=lambda row: row["normalized_index"])
    if len({row["normalized_index"] for row in table}) != 316:
        raise ValueError("Duplicate private code indices")
    expected_table = b"".join(struct.pack("<HHI", row["normalized_index"], row["length"], row["stream_offset"]) for row in table)
    if bank[0x400:0x400 + len(expected_table)] != expected_table:
        raise ValueError("Private lookup table differs")
    elf, elf_writes = compose_elf(original, bank, design, storage)
    hook_verifier = module(checked_input(policy["hook_verifier"]), "private_bank_hook_verifier")
    hook_verification = hook_verifier.validate_built_elf(elf, bank)
    serializer = module(checked_input(draft_policy["serializer"]), "private_bank_serializer")
    ini, serialization = serializer.serialize_ini(old_ini, entries, mapping, read(checked_input(draft_policy["token_policy"])))
    parser = module(checked_input(draft_policy["parser_oracle"]), "private_bank_parser_oracle")
    serialization["original_code_parser_verification"] = parser.verify_payload(original, ini, serialization)
    relocate = module(checked_input(policy["relocator"]), "private_bank_relocator")
    writes = relocate.plan_relocation(source, elf, read(checked_input(policy["relocation_spec"])))
    absolute = ini_loc["offset_bytes"]
    writes.append(ExpectedWrite("browser-message-records", "Frozen493 translated values with private glyph codes;87 raw records preserved", absolute, absolute, absolute + len(old_ini), sha(old_ini), ini))
    writes = verify_writes(source, writes)
    report = {"schema_version": 1, "purpose": "native-font-preserving-private-bank-browser", "input_policy": policy["input_policy"], "release_eligible": False,
              "source": {"path": str(source.relative_to(ROOT)), **baseline}, "inputs": {"path": str(inputs.relative_to(ROOT)), **identity(inputs)},
              "builder": {"path": str(Path(__file__).relative_to(ROOT)), **identity(Path(__file__))}, "boot_intervention": None,
              "mapping": mapping_rows, "serialization": serialization, "elf_component_writes": elf_writes, "writes": [w.record() for w in writes],
              "font_bank": design["bank"], "hook_instruction_verification": hook_verification, "mechanical_gates": {"original_command_generation": len(glyphs), "original_reader_numeric_lookups": 580},
              "protected": {"original_font_blob_byte_identity": True, "original_font_records_and_all7896_streams": True, "defined_CP932_codes_unassigned": True, "original_ELF_segment_and_BSS": True, "original_NF_disk_extent_untouched": True},
              "wording": "Frozen493 reviewed draft unchanged; final human approval pending", "claim_limit": "Static native-font preservation and private-bank build; loader, cache, pixels, routes and final wording require separate evidence."}
    return writes, report, elf, ini, glyphs, relocate


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--iso", required=True, type=Path)
    parser.add_argument("--inputs", required=True, type=Path)
    parser.add_argument("--font", type=Path, default=ROOT / "local/fonts/NotoSansKR-Bold.otf")
    parser.add_argument("--output-dir", required=True, type=Path)
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    out = args.output_dir.resolve()
    if not out.is_relative_to(ROOT / "work"):
        parser.error("Use a new work/ output folder")
    source = args.iso.resolve()
    writes, report, elf, ini, glyphs, relocate = plan(source, args.inputs.resolve(), args.font.resolve())
    artifact_path = out / "browser-private-bank.iso"
    if args.verify:
        saved = read(out / "build-report.json")
        artifact = saved.pop("artifact")
        fs = saved.pop("filesystem_verification")
        if saved != report or audit_image(source, artifact_path, writes) != {k: artifact[k] for k in ("size_bytes", "sha256", "changed_bytes")}:
            raise ValueError("Complete final-write reproducibility audit failed")
        if (out / "NF25_CD.ELF").read_bytes() != elf or (out / "MESSAGE.INI").read_bytes() != ini or read(out / "glyph-outlines.json") != json.loads(json.dumps(glyphs)):
            raise ValueError("Derived component outputs differ")
        if relocate.verify_filesystems(source, artifact_path, elf, ini) != fs:
            raise ValueError("Both filesystem content audits differ")
        print(json.dumps({"verified": True, "glyphs": len(glyphs), "translated_units": 493}))
        return
    out.mkdir(parents=True, exist_ok=False)
    filesystem_result = {}
    def validate(candidate):
        filesystem_result.update(relocate.verify_filesystems(source, candidate, elf, ini))
    artifact = create_image(source, artifact_path, writes, validate=validate)
    report["filesystem_verification"] = filesystem_result
    report["artifact"] = {"path": str(artifact_path.relative_to(ROOT)), **artifact}
    (out / "NF25_CD.ELF").write_bytes(elf)
    (out / "MESSAGE.INI").write_bytes(ini)
    (out / "glyph-outlines.json").write_text(json.dumps(glyphs, ensure_ascii=False, indent=2) + "\n")
    (out / "build-report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({"output": str(out.relative_to(ROOT)), "glyphs": len(glyphs), "translated_units": 493, "artifact": artifact}))


if __name__ == "__main__":
    main()
