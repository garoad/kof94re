#!/usr/bin/env python3
"""Build an explicitly non-release full-browser experiment from immutable inputs.

Cell assignment and INI grammar are adopted, hashed inputs. This builder does
not search for free space, shorten wording, or confer release eligibility.
"""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys

sys.dont_write_bytecode = True
from fontTools.ttLib import TTFont
import browser_font_codec as codec
from browser_hangul import outline, read_asset, ELF_SHA, FONT_SPEC
from build_poc import ExpectedWrite, create_image, audit_image, verify_writes
from disc import ROOT, PROFILE, identity, verify, open_disc


def sha(data):
    return hashlib.sha256(data).hexdigest()


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def checked_input(record):
    path = ROOT / record["path"]
    if identity(path) != {k: record[k] for k in ("size_bytes", "sha256")}:
        raise ValueError(f"Declared input differs: {record['path']}")
    return path


def module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    result = importlib.util.module_from_spec(spec)
    sys.modules[name] = result
    spec.loader.exec_module(result)
    return result


def plan(source, inputs, font_path):
    policy = read(inputs)
    if policy.get("input_policy") != "development-poc-only" or policy.get("release_eligible") is not False:
        raise ValueError("Only explicit, non-release development inputs are accepted")
    for record in policy["dependencies"]:
        checked_input(record)
    baseline = verify(source, PROFILE)
    font_spec = read(FONT_SPEC)["font"]
    if identity(font_path) != {k: font_spec[k] for k in ("size_bytes", "sha256")}:
        raise ValueError("Font differs from its pinned, licensed source")
    draft = read(checked_input(policy["translation_projection"]))
    entries = draft["entries"]
    if len(entries) != 493 or len({e["unit_id"] for e in entries}) != 493:
        raise ValueError("The adopted full-browser population must contain all 493 unique IDs")
    if any(not isinstance(e["authored_translation"], str) or not e["authored_translation"].strip() for e in entries):
        raise ValueError("Missing selected translation")
    if draft["distribution_eligible"] is not False or draft["product_build_input"] is not False:
        raise ValueError("This experiment consumes the frozen reviewed draft under an explicit development policy")
    # This verifier checks source fields, control order, names, numbers, buttons,
    # approved voice input and independent-review linkage of the frozen draft.
    subprocess.run([sys.executable, "-B", "-I", str(checked_input(policy["draft_verifier"])), "--verify"],
                   check=True, stdout=subprocess.DEVNULL, timeout=120)
    with open_disc(source) as disc:
        old_elf, elf_loc = read_asset(disc, "/NF25_CD.ELF;1", baseline["size_bytes"])
        old_ini, ini_loc = read_asset(disc, "/NF/MESSAGE.INI;1", baseline["size_bytes"])
    if sha(old_elf) != ELF_SHA or sha(old_ini) != draft["source_asset"]["sha256"]:
        raise ValueError("Source browser assets differ")
    if checked_input(policy["oracle_source_INI"]).read_bytes() != old_ini:
        raise ValueError("Original reader oracle INI differs from the immutable ISO asset")
    blob = codec.Blob(old_elf)
    assignment = read(checked_input(policy["cell_assignment"]))
    mapping = assignment.get("mapping", assignment)
    chars = {c for e in entries for c in e["authored_translation"] if 0xAC00 <= ord(c) <= 0xD7A3 or c == "·"}
    if set(mapping) != chars:
        raise ValueError("Cell assignment differs from the complete current character demand")
    candidate = read(checked_input(policy["candidate_cells"]))
    candidates = {(r["ku"], r["ten"]): r for r in candidate["cells"]}
    protection = read(checked_input(policy["protected_cells"]))
    protected_cells = {(r["ku"], r["ten"]) for r in protection}
    for e in entries:
        for c in e["authored_translation"]:
            if c not in chars and ord(c) >= 0x80:
                pair = c.encode("cp932")
                if len(pair) == 2:
                    protected_cells.add(codec.sj2ku(*pair))
    if candidate["source_elf_sha256"] != sha(old_elf):
        raise ValueError("Cell specification is for another source ELF")
    modified = bytearray(old_elf)
    selected = set()
    writes, glyphs, final_mapping = [], [], {}
    command_oracle = module(checked_input(policy["command_oracle"]), "browser_full_command_oracle")
    with TTFont(font_path) as font:
        for char, adopted in mapping.items():
            cell = adopted["ku"], adopted["ten"]
            if cell in selected or cell not in candidates or cell in protected_cells:
                raise ValueError("Duplicate or unknown cell assignment")
            selected.add(cell)
            spec = candidates[cell]
            if spec["protected"] or not spec["poc_eligible"] or spec["known_used"]:
                raise ValueError("Cell conflicts with a protected or known source consumer")
            address, capacity = blob.span(*cell)
            code = codec.ku2sj(*cell)
            before = blob.stream(*cell)
            if code[1] == 0x5C or adopted["sjis_hex"] != code.hex():
                raise ValueError("Cell encoding violates the adopted conservative policy")
            if spec["source_stream_sha256"] != sha(before) or capacity != spec["source_stream_size"]:
                raise ValueError("Cell preimage differs")
            data, contours = outline(font, char)
            if not 2 < capacity <= 512 or len(data) > capacity:
                raise ValueError(f"Glyph exceeds the adopted existing extent: {char}")
            offset = blob.o + address
            padded = data + bytes(capacity - len(data))
            _, commands, _ = command_oracle.run_stream(old_elf, padded)
            if commands != command_oracle.outline_to_words(contours) or len(commands) != codec.cmd_words(contours):
                raise ValueError("Original glyph-command generator disagrees with the selected font geometry")
            modified[offset:offset + capacity] = padded
            final_mapping[char] = {"ku": cell[0], "ten": cell[1], "sjis_hex": code.hex(),
                                   "elf_offset": offset, "capacity": capacity,
                                   "encoded_bytes": len(data), "command_words": codec.cmd_words(contours),
                                   "source_sha256": sha(before), "stream_sha256": sha(padded)}
            glyphs.append({"character": char, "contours": contours, **final_mapping[char]})
            absolute = elf_loc["offset_bytes"] + offset
            writes.append(ExpectedWrite("browser-glyph-U%04X" % ord(char), "adopted existing outline-stream extent",
                                        absolute, absolute, absolute + capacity, sha(before), padded))
    after = codec.Blob(bytes(modified))
    if modified[:blob.o + blob.data_off] != old_elf[:blob.o + blob.data_off] or modified[blob.o + blob.used_end():] != old_elf[blob.o + blob.used_end():]:
        raise ValueError("ELF code, font header or trailing data changed")
    for ku in range(1, 85):
        for ten in range(1, 95):
            cell = ku, ten
            if after.span(*cell) != blob.span(*cell):
                raise ValueError("A protected outline-record extent changed")
            if cell not in selected and after.stream(*cell) != blob.stream(*cell):
                raise ValueError("An unselected glyph stream changed")
    renderer = module(checked_input(policy["renderer_oracle"]), "browser_full_renderer_oracle")
    for char, m in final_mapping.items():
        jis = ((m["ku"] + 32) << 8) | (m["ten"] + 32)
        for route in ("A", "B"):
            query = renderer.render_probe(bytes(modified), int(m["sjis_hex"], 16), route)
            if query != {"a3_jis": jis, "t2_flag": 0}:
                raise ValueError(f"Original flag-0 renderer lookup does not reach its adopted glyph: {char}")
    serializer_path = checked_input(policy["serializer"])
    serializer = module(serializer_path, "browser_full_serializer")
    token_policy = read(checked_input(policy["token_policy"]))
    ini, serialization_report = serializer.serialize_ini(old_ini, entries, final_mapping, token_policy)
    if len(ini) != len(old_ini):
        raise ValueError("The adopted INI file extent must remain unchanged")
    oracle_path = checked_input(policy["parser_oracle"])
    parser_oracle = module(oracle_path, "browser_full_parser_oracle")
    # Executable bytes are unchanged; this oracle pins their immutable ELF
    # source independently and runs the real two-pass reader on the new INI.
    serialization_report["original_code_parser_verification"] = parser_oracle.verify_payload(old_elf, ini, serialization_report)
    absolute = ini_loc["offset_bytes"]
    # Composition is one atomic rewrite of the established numeric-record file.
    # Serializer checks retained prefixes/suffixes, all 87 excluded records,
    # content, ID order, controls and termination; no filesystem writer exists.
    writes.append(ExpectedWrite("browser-message-records", "493 variable-length quoted values; 87 raw records retained; terminal padding",
                                absolute, absolute, absolute + len(old_ini), sha(old_ini), ini))
    writes = verify_writes(source, writes)
    report = {"schema_version": 1, "input_policy": policy["input_policy"], "release_eligible": False,
              "source": {"path": str(source.relative_to(ROOT)), **baseline},
              "inputs": {"path": str(inputs.relative_to(ROOT)), **identity(inputs)},
              "builder": {"path": str(Path(__file__).relative_to(ROOT)), **identity(Path(__file__))},
              "font": {k: font_spec[k] for k in ("name", "version", "sha256", "size_bytes", "license", "source_commit", "source_url")},
              "mapping": final_mapping, "serialization": serialization_report,
              "units": [{"unit_id": e["unit_id"], "message_key": e["message_key"],
                         "target_text": e["authored_translation"], "source_sha256": e["source_record"]["source_sha256"]} for e in entries],
              "writes": [w.record() for w in writes], "boot_intervention": None,
              "protected": {"elf_code_unchanged": True, "all_7896_record_extents_unchanged": True,
                            "all_unselected_glyph_streams_unchanged": True, "INI_file_size_unchanged": True,
                            "ISO_UDF_metadata_unchanged": True},
              "mechanical_gates": {"all_selected_original_command_oracles": len(glyphs),
                                   "all_selected_A_B_flag0_lookup_oracles": len(glyphs),
                                   "complete_original_reader_numeric_lookups": 580},
              "unresolved": policy["unresolved"],
              "claim_limit": "Full frozen browser draft inserted in a non-release experiment; static known-source protection and flag-0 checks do not certify unknown web/user-string consumers, final wording, layout or all routes."}
    return writes, report, bytes(modified), ini, glyphs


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
        parser.error("Use a new work/ output directory")
    writes, report, elf, ini, glyphs = plan(args.iso.resolve(), args.inputs.resolve(), args.font.resolve())
    if args.verify:
        saved = read(out / "build-report.json")
        artifact = saved.pop("artifact")
        if saved != report or audit_image(args.iso.resolve(), out / "browser-full.iso", writes) != {k: artifact[k] for k in ("size_bytes", "sha256", "changed_bytes")}:
            raise ValueError("Complete final-write/reproducibility verification failed")
        if (out / "NF25_CD.ELF").read_bytes() != elf or (out / "MESSAGE.INI").read_bytes() != ini or read(out / "glyph-outlines.json") != json.loads(json.dumps(glyphs)):
            raise ValueError("Derived component outputs differ from the same build graph")
        print(json.dumps({"verified": True, "glyphs": len(glyphs), "units": len(report["units"])}))
        return
    out.mkdir(parents=True, exist_ok=False)
    artifact = create_image(args.iso.resolve(), out / "browser-full.iso", writes)
    report["artifact"] = {"path": str((out / "browser-full.iso").relative_to(ROOT)), **artifact}
    for name, data in (("NF25_CD.ELF", elf), ("MESSAGE.INI", ini)):
        (out / name).write_bytes(data)
    (out / "glyph-outlines.json").write_text(json.dumps(glyphs, ensure_ascii=False, indent=2) + "\n")
    (out / "build-report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({"output": str(out.relative_to(ROOT)), "glyphs": len(glyphs), "units": len(report["units"]), "artifact": artifact}))


if __name__ == "__main__":
    main()
