#!/usr/bin/env python3
"""Verify frozen source-text regions, provenance and current-document projections."""

import argparse
from collections import Counter
import importlib.util
from pathlib import Path
import re
import struct
import sys
from PIL import Image, ImageChops

ROOT = next(p for p in Path(__file__).resolve().parents if (p / 'config/source-profile.json').is_file())
BASE = ROOT / 'work/scope/menu-text-targets-2026-11-16'
sys.path.insert(0, str(ROOT / 'tools'))
sys.path.insert(0, str(BASE))
from evidence import encode, freeze, preservation, read, ref, reference, require, sha
import grc_graphics_catalog as graphics
from ee_probe import Executable
from grc import decompress


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    value = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(value)
    return value


def bounds(image, seed):
    require(len(seed) == 4 and all(type(v) is int for v in seed), 'Malformed source coordinates')
    x, y, w, h = seed
    require(w > 0 and h > 0 and 0 <= x < x + w <= image.width and 0 <= y < y + h <= image.height, 'Source coordinates exceed image')
    region = image.crop((x, y, x + w, y + h))
    rgb = region.convert('RGB')
    background = rgb.getpixel((0, 0))
    box = ImageChops.difference(rgb, Image.new('RGB', rgb.size, background)).getbbox()
    require(box is not None, 'Empty source transcription')
    left, top, right, bottom = box
    return [x + left, y + top, right - left, bottom - top], sha(region.tobytes()), list(background)


def source_checks(report):
    for key in ('catalog', 'initial_catalog', 'visual_review', 'followup_source_survey', 'gallery', 'contact_sheet',
                'source_executable', 'producer', 'document_update_tool', 'checker', 'prior_checkpoint', 'prior_checkpoint_validation', 'prior_tests'):
        reference(report[key])
    require(report['checker'] == ref(Path(__file__)), 'Current checker differs from frozen record')
    catalog = read(reference(report['catalog']))
    original = read(reference(report['initial_catalog']))
    source = read(reference(catalog['source_manifest']))
    spec = graphics.load_spec(reference(catalog['source_profile']))
    reference(catalog['previous_poc_review'])
    for document in (catalog, original):
        reference(document['producer'])
        reference(document['transcription_tool'])
    require(catalog['initial_catalog'] == report['initial_catalog'] and catalog['source_image'] == report['source_image'] == source['source_image'], 'Source catalog lineage differs')
    profile = read(ROOT / 'config/source-profile.json')
    require(all(report['original_iso'][k] == report['source_image'][k] == profile[k] for k in ('sha256', 'size_bytes')), 'Fixed original ISO identity differs')
    old_files = read(reference(report['preservation']['manifest']))['files']
    require(next({k: r[k] for k in ('path', 'size_bytes', 'sha256')} for r in old_files if r['path'] == report['original_iso']['path']) == report['original_iso'], 'Original ISO preservation binding differs')
    iso = ROOT / report['original_iso']['path']
    require(iso.stat().st_size == profile['size_bytes'], 'Original ISO extent changed')
    elf_data = reference(report['source_executable']).read_bytes()
    require(len(elf_data) == spec['executable']['size_bytes'] and sha(elf_data) == spec['executable']['sha256'], 'Fixed ELF differs')
    elf = Executable(elf_data)
    for guard in spec['consumer_guards']:
        start = elf.offset(guard['virtual_address'], guard['size_bytes'])
        require(sha(elf_data[start:start + guard['size_bytes']]) == guard['sha256'], 'Menu consumer source guard differs')
    records = {r['file_id']: r for r in source['files']}
    require(set(records) == {s['file_id'] for s in catalog['sources']} == {e['file_id'] for e in spec['entries']}, 'Ten-file source cohort differs')
    images, stored_bytes, decoded_bytes = {}, 0, 0
    with iso.open('rb') as disc:
        for entry in spec['entries']:
            row = records[entry['file_id']]
            source_row = next(s for s in catalog['sources'] if s['file_id'] == entry['file_id'])
            decoded = graphics.verify_asset(row, ROOT / 'work/scope/grc-menu')
            require(source_row['stored_source'] == row['stored_source'] and source_row['decoded_source'] == row['source'] and
                    source_row['surface'] == row['surfaces'][0] and source_row['format_state'] == entry['format_state'] and
                    source_row['selector_index'] == entry['selector_index'], 'Source layout/binding was promoted or altered')
            disc.seek(row['stored_source']['offset_bytes'])
            stored = disc.read(row['stored_source']['size_bytes'])
            require(sha(stored) == entry['stored_sha256'] and stored == (ROOT / 'work/scope/grc-menu' / row['stored_path']).read_bytes(), 'Live ISO menu extent differs')
            table = spec['compiled_file_table']['virtual_address'] + entry['compiled_index'] * 32
            pointer = struct.unpack_from('<I', elf_data, elf.offset(table))[0]
            filename = elf_data[elf.offset(pointer, 128):elf.offset(pointer, 128) + 128].split(b'\0')[0].decode('ascii').replace('\\', '/')
            select = spec['filename_selection']['virtual_address'] + entry['selector_index'] * 32
            selected = elf_data[elf.offset(select, 32):elf.offset(select, 32) + 32].split(b'\0')[0].decode('ascii').replace('\\', '/')
            require(filename == entry['iso_path'] == '/DATA/' + selected + ';1', 'Compiled menu source selection differs')
            with Image.open(reference(source_row['preview'])) as image:
                image.load()
                require(image.mode == 'P' and image.size == (640, 448) and image.tobytes() == decoded[1024:], 'Native source pixels differ')
                images[entry['file_id']] = image.copy()
            stored_bytes += len(stored)
            decoded_bytes += len(decoded)
    return catalog, original, images, iso, elf, {'stored_bytes': stored_bytes, 'decoded_bytes': decoded_bytes,
                                              'source_files': len(records), 'fixed_consumer_guards': len(spec['consumer_guards'])}


def region_checks(report, catalog, original, images):
    transcriptions = module('frozen_menu_transcriptions', reference(catalog['transcription_tool']))
    definitions = {('kof94.menu-text.' + t['label_id']): (f'kof94.disc-file.{file_id}', t)
                   for file_id, labels in transcriptions.LABELS.items() for t in labels}
    targets = catalog['targets']
    require(len(targets) == len(definitions) and {t['target_id'] for t in targets} == set(definitions), 'Source region denominator/IDs differ')
    old_targets = {t['target_id']: t for t in original['targets']}
    corrections = {c['target_id']: c for c in catalog['region_corrections']}
    require(len(corrections) == 22, 'Key-row correction population differs')
    sources = {s['file_id']: s for s in catalog['sources']}
    prior = {t['block_id']: t for t in read(reference(catalog['previous_poc_review']))['text_blocks']}
    for target in targets:
        key = target['target_id']
        file_id, definition = definitions[key]
        expected_seed = definition['review_seed_xywh'].copy()
        corrected = file_id == 'kof94.disc-file.379' and 60 <= expected_seed[1] <= 300
        if corrected:
            expected_seed[1] += 4
        require((key in corrections) == corrected and target['review_seed_xywh'] == expected_seed and
                target['source_file_id'] == file_id and target['source_text'] == definition['source_text'] == old_targets[key]['source_text'] and
                target['role'] == definition['role'], 'Transcription or corrected seed differs: ' + key)
        surface = sources[file_id]['surface']
        require(target['source_asset_id'] == surface['asset_id'] and target['iso_path'] == sources[file_id]['iso_path'] and
                target['source_pixels_sha256'] == surface['pixels_sha256'] and
                target['source_palette_rgba_sha256'] == surface['palette_rgba_sha256'], 'Target source identity differs')
        measured, seed_sha, background = bounds(images[file_id], expected_seed)
        require(target['bounds_xywh'] == measured and target['review_seed_pixels_sha256'] == seed_sha and
                target['seed_background_rgb'] == background, 'Measured source coordinates differ')
        x, y, w, h = measured
        source_crop = images[file_id].crop((x, y, x + w, y + h))
        with Image.open(reference(target['crop'])) as crop:
            require(crop.mode == 'P' and crop.size == (w, h) and crop.tobytes() == source_crop.tobytes() and
                    crop.getpalette() == source_crop.getpalette() and sha(crop.tobytes()) == target['crop_pixels_sha256'], 'Crop pixels/palette differ')
        if corrected:
            correction = corrections[key]
            require(h == 20 and y == 66 + ((expected_seed[1] - 64) // 24) * 24 and
                    correction['before_seed_xywh'] == old_targets[key]['review_seed_xywh'] and
                    correction['before_crop'] == old_targets[key]['crop'] and correction['after_crop'] == target['crop'] and
                    correction['before_bounds_xywh'] == old_targets[key]['bounds_xywh'] and correction['after_bounds_xywh'] == measured,
                    'Full key-row correction lineage differs')
            reference(correction['before_crop'])
        else:
            require(target == old_targets[key], 'An uncorrected target changed')
        require(target['source_review_state'] == 'agent-verified-source-text' and target['translation_state'] == 'not-started' and target['translation'] is None,
                'Source discovery was promoted to translation adoption')
        require('not an approved edit/background mask' in target['bounds_role'], 'Source bounds became an editable mask')
        if target['previous_poc_label_id'] is not None:
            label = prior[target['previous_poc_label_id']]
            require(label['source_text'] == target['source_text'] and file_id == 'kof94.disc-file.375', 'PoC overlap differs')
        if target['protected_control']:
            control = target['protected_control']
            cb, cs, bg = bounds(images[file_id], control['review_seed_xywh'])
            require(control['bounds_xywh'] == cb and control['seed_pixels_sha256'] == cs and control['background_rgb'] == bg and
                    control['policy'] == 'preserve button symbol' and cb[0] + cb[2] <= x, 'Button symbol boundary/preservation differs')
        require(target['source_spelling_group'] == 'kof94.menu-spelling.' + sha(target['source_text'].encode())[:12], 'Stable spelling group differs')
    spellings = Counter(t['source_text'] for t in targets)
    expected_groups = [{'group_id': 'kof94.menu-spelling.' + sha(text.encode())[:12], 'source_text': text,
                        'target_ids': [t['target_id'] for t in targets if t['source_text'] == text]} for text in sorted(spellings)]
    require(catalog['spelling_groups'] == expected_groups, 'Spelling duplicate links differ')
    statistics = {**catalog['statistics'], 'source_files_reviewed': len(images), 'source_text_regions': len(targets),
                  'unique_source_spellings': len(spellings), 'previous_poc_regions_reused': sum(t['previous_poc_label_id'] is not None for t in targets),
                  'additional_source_regions_catalogued': sum(t['previous_poc_label_id'] is None for t in targets),
                  'protected_button_symbols': sum(t['protected_control'] is not None for t in targets)}
    require(statistics == catalog['statistics'] and [statistics[k] for k in ('source_text_regions', 'unique_source_spellings', 'previous_poc_regions_reused')] == [88, 62, 3], 'Catalog statistics differ')
    require(all(statistics[k] == 0 for k in ('source_region_transcriptions_unresolved', 'full_runtime_variant_populations_resolved', 'translation_adoptions', 'new_product_builds', 'new_runtime_sessions', 'new_OCR_runs', 'new_test_runs')), 'Unperformed action or scope closure was credited')
    review = read(reference(report['visual_review']))
    reference(review['producer'])
    require(review['catalog'] == report['catalog'] and review['full_native_primary_sources_reviewed'] == [s['preview'] for s in catalog['sources']] and
            review['final_regions_reviewed'] == [{'target_id': t['target_id'], 'crop': t['crop'], 'source_text': t['source_text'],
                                               'state': 'source-transcription-and-region-confirmed'} for t in targets], 'Actual final review bindings differ')
    require(review['initial_crop_review']['regions_inspected'] == len(targets) and review['corrected_crop_review']['regions_inspected'] == len(corrections) and
            set(review['initial_crop_review']['correction_target_ids']) == set(corrections) and
            review['regions_by_source_file'] == dict(Counter(t['source_file_id'] for t in targets)), 'Visual review populations differ')
    for item in review['initial_crop_review']['sheets'] + review['corrected_crop_review']['sheets']:
        reference(item)
    return review, statistics


def followup_checks(report, catalog, review, iso, elf):
    survey = read(reference(report['followup_source_survey']))
    for key in ('producer', 'inventory', 'transform_inventory', 'source_executable'):
        reference(survey[key])
    inventory = read(reference(survey['inventory']))
    menu_files = [r for r in inventory['files'] if r['iso_path'].rsplit('/', 1)[1].startswith('MENU_')]
    primary_ids = [s['file_id'] for s in catalog['sources']]
    require(survey['menu_files'] == menu_files and survey['menu_filename_population']['value'] == len(menu_files) == 17 and
            survey['primary_catalog_file_ids'] == primary_ids and
            survey['remaining_source_file_ids'] == [r['file_id'] for r in menu_files if r['file_id'] not in primary_ids], 'Filename cohort/remaining sources differ')
    require(survey['source_executable'] == report['source_executable'] and survey['source_image'] == report['source_image'], 'Additional survey revision differs')
    transformed = {r['iso_path']: r for r in read(reference(survey['transform_inventory']))['assets']}
    rows = survey['new_source_preview_candidates']
    require([r['file_id'] for r in rows] == [f'kof94.disc-file.{n}' for n in (376, 388, 389, 398, 405)], 'Additional candidate cohort differs')
    require(review['followup_survey'] == report['followup_source_survey'] and len(review['followup_source_observations']) == len(rows), 'Additional visual-review cohort differs')
    with iso.open('rb') as disc:
        for row, observation in zip(rows, review['followup_source_observations']):
            entry = next(r for r in menu_files if r['file_id'] == row['file_id'])
            require(row['inventory_entry'] == entry and row['iso_path'] == entry['iso_path'] and all(observation[k] == v for k, v in row.items()), 'Additional candidate/visual source binding differs')
            pointer = struct.unpack_from('<I', elf.data, elf.offset(entry['compiled_entry_va']))[0]
            start = elf.offset(pointer, 128)
            require(pointer == entry['filename_pointer_va'] and elf.data[start:start + 128].split(b'\0')[0].decode('ascii').replace('\\', '/') == entry['iso_path'], 'Additional filename pointer differs')
            disc.seek(entry['offset_bytes'])
            stored = disc.read(entry['size_bytes'])
            require(stored == reference(row['stored']).read_bytes() and sha(stored) == entry['sha256'], 'Additional live ISO extent differs')
            transform = transformed[entry['iso_path']]
            decoded = decompress(stored, limit=transform['decoded_size'])
            require(decoded.data == reference(row['decoded']).read_bytes() and sha(decoded.data) == transform['decoded_sha256'] and
                    decoded.consumed == transform['consumed'] == len(stored) and len(decoded.data) == transform['decoded_size'], 'Additional GRC decoding differs')
            with Image.open(reference(row['native_source_preview'])) as picture:
                picture.load()
                rgb_palette = bytes(v for i in range(256) for v in decoded.data[i * 4:i * 4 + 3])
                require(picture.mode == 'P' and list(picture.size) == row['preview_dimensions'] and picture.tobytes() == decoded.data[1024:] and
                        bytes(picture.getpalette()) == rgb_palette and sha(decoded.data[1024:]) == row['pixel_sha256'] and
                        sha(decoded.data[:1024]) == row['palette_rgba_sha256'], 'Additional preview pixels/palette differ')
                previous = row['old_basename_preview_comparison']
                with Image.open(reference(previous['preview'])) as old_picture:
                    matches = old_picture.size == picture.size and old_picture.convert('RGB').tobytes() == picture.convert('RGB').tobytes()
                require(matches == previous['rgb_matches_this_full_path_source'], 'Basename-preview comparison differs')
            require(row['layout_state'] == 'source-preview-candidate' and row['full_runtime_display_scope'] == 'unresolved', 'Additional runtime scope promoted')
    movie = next(r for r in review['followup_source_observations'] if r['file_id'] == 'kof94.disc-file.398')
    require(len(movie['phrase_candidates']) == 6 and sum(p['source_text'] is None for p in movie['phrase_candidates']) == 2, 'Movie candidates/pending quotation transcription differ')
    return {'menu_filename_candidates': len(menu_files), 'remaining_menu_files': len(survey['remaining_source_file_ids']),
            'additional_path_bound_previews': len(rows), 'movie_phrase_candidates': 6}


def verify_evidence(report):
    catalog, original, images, iso, elf, source_result = source_checks(report)
    review, statistics = region_checks(report, catalog, original, images)
    followups = followup_checks(report, catalog, review, iso, elf)
    require(report['statistics'] == {**statistics, 'crop_rectangles_corrected': 22,
            'menu_filename_candidates': followups['menu_filename_candidates'], 'remaining_menu_files_outside_primary_cohort': followups['remaining_menu_files'],
            'additional_path_bound_source_previews': followups['additional_path_bound_previews'], 'additional_movie_phrase_candidates': 6}, 'Report statistics differ')
    require(report['population']['value'] == 88 and report['population']['whole_game_translation_unit_denominator'] is None and
            report['population']['GRC_content_consumer_unresolved'] == 52 and report['population']['existing_menu_source_scope_rows_unresolved'] == 10,
            'Source review silently closed whole-game scope')
    decision = report['direction_decision']
    require(decision['state'] == 'adopted' and decision['authority'] == 'user' and decision['user_statement'] == '번역 대상을 찾는거에 집중해서 진행하자', 'Adopted user direction differs')
    reference(decision['baseline'])
    prior = read(reference(report['prior_checkpoint_validation']))
    require(prior['state'] == 'passed' and prior['report'] == report['prior_checkpoint'], 'Historical palette result validation differs')
    tests = reference(report['prior_tests']).read_text()
    require('Ran 61 tests' in tests and 'OK' in tests, 'Reused passing test evidence differs')
    kept = preservation()
    require(kept['preserved_files'] == report['preservation']['files'], 'Preservation denominator differs')
    return {'schema_version': 1, 'state': 'passed', 'report': ref(BASE / 'record.json'), 'checker': ref(Path(__file__)),
            'catalog': report['catalog'], 'statistics': report['statistics'], 'source': source_result,
            'followups': followups, 'preservation': kept, 'new_test_runs': 0, 'new_runtime_sessions': 0}


def verify_documents(report, validation):
    require(validation['state'] == 'passed' and validation['report'] == ref(BASE / 'record.json') and
            validation['checker'] == ref(Path(__file__)), 'Current checkpoint validation identity differs')
    writer = module('menu_target_document_projection', reference(report['document_update_tool']))
    expected = writer.project(report, validation)
    require(set(expected) == set(writer.WRITES), 'Seven-document projection denominator differs')
    plan = read(BASE / 'document-write-plan.json')
    require(plan['record'] == validation['report'] and plan['validation'] == ref(BASE / 'validation.json') and
            plan['document_update_tool'] == report['document_update_tool'] and len(plan['writes']) == len(writer.WRITES) == 7 and
            {r['path'] for r in plan['writes']} == set(writer.WRITES), 'Document write plan/identities differ')
    archive = {r['path']: r for r in read(reference(plan['previous_documents']))['files']}
    documents = []
    for item in plan['writes']:
        name = item['path']
        final = expected[name].encode()
        require(reference(item['projection']).read_bytes() == final and (ROOT / name).read_bytes() == final and ref(name) == item['after'], 'Final projected document differs: ' + name)
        if name in writer.ADDED:
            require(item['before'] is None and item['before_mtime_ns'] is None, 'New document pre-image differs')
        else:
            require(item['before'] == {k: archive[name][k] for k in ('path', 'size_bytes', 'sha256')} and item['before_mtime_ns'] == archive[name]['mtime_ns'], 'Archived document pre-image differs')
        documents.append(ref(name))
    scope = read(ROOT / 'docs/scope-status.json')
    text = read(ROOT / 'docs/text-map.json')
    index = read(ROOT / 'docs/translation-targets.json')
    require(scope['next_action'] == report['next_action'] and scope['current_direction']['user_statement'] == report['direction_decision']['user_statement'] and
            next(s for s in scope['steps'] if s['id'] == 'graphics-and-containers')['menu_text_targets_checkpoint']['catalog'] == report['catalog'], 'Current direction/source checkpoint differs')
    require(text['population']['value'] is None and text['independent_audit']['resource_counts']['GRC_content_unresolved'] == 52 and
            text['independent_audit']['resource_counts']['GRC_menu_source_checkpoint']['scope_rows_unresolved'] == 10 and
            index['authoritative_catalog'] == report['catalog'] and len(index['targets']) == 88 and len(index['spelling_groups']) == 62 and
            index['product_build_input'] is False, 'Projected scope or source-index authority differs')
    for match in re.finditer(r'\[[^\]]*\]\(([^)]+)\)', expected['docs/translation-targets.md']):
        link = match.group(1)
        require((ROOT / 'docs' / link).resolve().is_file(), 'Target-index link does not exist: ' + link)
    promotion = read(BASE / 'promotion.json')
    require(promotion['write_plan'] == ref(BASE / 'document-write-plan.json') and promotion['documents'] == documents, 'Final promotion identities differ')
    return {'schema_version': 1, 'state': 'passed', 'record': ref(BASE / 'record.json'), 'validation': ref(BASE / 'validation.json'),
            'checker': ref(Path(__file__)), 'write_plan': ref(BASE / 'document-write-plan.json'), 'documents': documents,
            'document_writes': len(documents), 'final_source_index_regions': len(index['targets'])}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--documents', action='store_true')
    parser.add_argument('--final', action='store_true', help='Check current documents and preserved upstream files after final writes')
    args = parser.parse_args()
    report = read(BASE / 'record.json')
    if args.documents or args.final:
        documents = verify_documents(report, read(BASE / 'validation.json'))
        freeze(BASE / 'documents-validation.json', documents)
        if args.final:
            kept = preservation()
            freeze(BASE / 'final-preservation.json', {'schema_version': 1, 'state': 'passed', 'after_final_document_writes': True,
                   'record': ref(BASE / 'record.json'), 'validation': ref(BASE / 'validation.json'),
                   'document_validation': ref(BASE / 'documents-validation.json'), 'checker': ref(Path(__file__)),
                   'preservation': kept, 'current_documents': documents['documents']})
            print({'state': 'passed', 'document_writes': documents['document_writes'], 'preserved_files': kept['preserved_files'], 'git_staging_preserved': kept['git_staging_preserved']})
        else:
            print({'state': 'passed', 'document_writes': documents['document_writes'], 'source_regions': documents['final_source_index_regions']})
    else:
        validation = verify_evidence(report)
        freeze(BASE / 'validation.json', validation)
        print({'state': 'passed', 'source_regions': validation['statistics']['source_text_regions'],
               'source_spellings': validation['statistics']['unique_source_spellings'], 'preserved_files': validation['preservation']['preserved_files']})


if __name__ == '__main__':
    main()
