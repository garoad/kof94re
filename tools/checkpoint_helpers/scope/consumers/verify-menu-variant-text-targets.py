#!/usr/bin/env python3
"""Verify the source-catalog delta and its current-document projections."""

import argparse
from collections import Counter
import importlib.util
from pathlib import Path
import re
import struct
import sys
from PIL import Image

ROOT = next(p for p in Path(__file__).resolve().parents if (p / 'config/source-profile.json').is_file())
BASE = ROOT / 'work/scope/menu-variant-text-targets-2026-11-16'
sys.path.insert(0, str(ROOT / 'tools'))
sys.path.insert(0, str(BASE))
from evidence import freeze, preservation, read, ref, reference, require, sha
from ee_probe import Executable
from grc import decompress


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


def identities(value, seen=None):
    seen = set() if seen is None else seen
    if isinstance(value, dict):
        if set(value) == {'path', 'size_bytes', 'sha256'}:
            key = (value['path'], value['size_bytes'], value['sha256'])
            if key not in seen:
                reference(value)
                seen.add(key)
        else:
            for child in value.values():
                identities(child, seen)
    elif isinstance(value, list):
        for child in value:
            identities(child, seen)
    return seen


def catalog_checks(report):
    identities(report)
    require(report['checker'] == ref(Path(__file__)), 'Frozen checker identity differs')
    catalog = read(reference(report['catalog']))
    identities(catalog)
    prior = read(reference(report['prior_checkpoint']))
    old = read(reference(report['prior_catalog']))
    previous = read(reference(report['prior_checkpoint_validation']))
    final = read(reference(report['prior_final_preservation']))
    require(previous['state'] == final['state'] == 'passed' and previous['report'] == final['record'] == report['prior_checkpoint'] and
            previous['catalog'] == prior['catalog'] == report['prior_catalog'] == catalog['prior_catalog'] and
            final['validation'] == report['prior_checkpoint_validation'] and final['document_validation'] == report['prior_document_validation'], 'Prior immutable validation chain differs')
    archived = read(reference(report['preservation']['previous_documents']))['files']
    require([{k: r[k] for k in ('path', 'size_bytes', 'sha256')} for r in archived] == final['current_documents'], 'Current pre-images differ from prior final documents')
    require(report['direction_decision_source'] == report['prior_checkpoint'] and report['direction_decision'] == prior['direction_decision'] and
            report['direction_decision']['decision_id'] == 'kof94.direction.translation-target-discovery.2026-11-16', 'Adopted user direction changed')
    require(catalog['prior_checkpoint'] == report['prior_checkpoint'] and catalog['prior_validation'] == report['prior_checkpoint_validation'] and
            catalog['source_survey'] == report['followup_source_survey'] and catalog['source_executable'] == report['source_executable'], 'New catalog lineage differs')
    require(catalog['targets'][:len(old['targets'])] == old['targets'] and catalog['sources'][:len(old['sources'])] == old['sources'] and
            len(old['targets']) == previous['statistics']['source_text_regions'] == 88, 'Previously reviewed objects changed')
    profile = read(ROOT / 'config/source-profile.json')
    require(all(profile[k] == report['source_image'][k] == report['original_iso'][k] for k in ('sha256', 'size_bytes')) and
            catalog['source_image'] == old['source_image'] == report['source_image'], 'Fixed ISO profile differs')
    survey = read(reference(report['followup_source_survey']))
    inventory = read(reference(report['disc_inventory']))
    transforms = {r['iso_path']: r for r in read(reference(report['transform_inventory']))['assets']}
    require(survey['inventory'] == report['disc_inventory'] and survey['transform_inventory'] == report['transform_inventory'], 'Source survey inputs differ')
    menu_files = [r for r in inventory['files'] if r['iso_path'].rsplit('/', 1)[1].startswith('MENU_')]
    ids = [s['file_id'] for s in catalog['sources']]
    remaining = [r['file_id'] for r in menu_files if r['file_id'] not in ids]
    require(menu_files == survey['menu_files'] and len(menu_files) == 17 and len(set(ids)) == len(ids) == 13 and
            report['menu_filename_population']['catalogued_file_ids'] == ids and
            report['menu_filename_population']['source_files_outside_catalog'] == remaining == [f'kof94.disc-file.{i}' for i in (386, 387, 388, 389)], 'Filename cohort or remaining sources differ')
    elf = Executable(reference(report['source_executable']).read_bytes())
    spec = read(reference(report['menu_source_profile']))
    for guard in spec['consumer_guards']:
        start = elf.offset(guard['virtual_address'], guard['size_bytes'])
        require(sha(elf.data[start:start + guard['size_bytes']]) == guard['sha256'], 'Preserved source consumer guard differs')
    images, stored_bytes, decoded_bytes = {}, 0, 0
    with (ROOT / report['original_iso']['path']).open('rb') as disc:
        for source in catalog['sources'][len(old['sources']):]:
            row = next(r for r in survey['new_source_preview_candidates'] if r['file_id'] == source['file_id'])
            entry = next(r for r in menu_files if r['file_id'] == source['file_id'])
            require(source['stored_source'] == row['inventory_entry'] == entry and source['decoded_source'] == row['decoded'] and
                    source['preview'] == row['native_source_preview'] and source['iso_path'] == entry['iso_path'], 'Full-path source identity differs')
            table_va = spec['compiled_file_table']['virtual_address'] + entry['compiled_index'] * spec['compiled_file_table']['record_stride']
            pointer = struct.unpack_from('<I', elf.data, elf.offset(table_va, 4))[0]
            filename = elf.data[elf.offset(pointer, 128):elf.offset(pointer, 128) + 128].split(b'\0')[0].decode('ascii').replace('\\', '/')
            require(table_va == entry['compiled_entry_va'] and pointer == entry['filename_pointer_va'] and filename == entry['iso_path'], 'Compiled filename lookup differs')
            disc.seek(entry['offset_bytes'])
            stored = disc.read(entry['size_bytes'])
            require(stored == reference(row['stored']).read_bytes() and sha(stored) == entry['sha256'], 'Live original ISO range differs')
            transform = transforms[entry['iso_path']]
            decoded = decompress(stored, limit=transform['decoded_size'])
            require(decoded.data == reference(row['decoded']).read_bytes() and sha(decoded.data) == transform['decoded_sha256'] and
                    decoded.consumed == transform['consumed'] == len(stored), 'Original GRC transformation differs')
            surface = source['surface']
            with Image.open(reference(source['preview'])) as image:
                image.load()
                rgb_palette = bytes(v for i in range(256) for v in decoded.data[i * 4:i * 4 + 3])
                require(image.mode == surface['pixel_format'] == 'P' and image.size == (surface['width'], surface['height']) == (640, 448) and
                        image.tobytes() == decoded.data[1024:] and bytes(image.getpalette()) == rgb_palette and
                        sha(image.tobytes()) == surface['pixels_sha256'] == row['pixel_sha256'] and
                        sha(decoded.data[:1024]) == surface['palette_rgba_sha256'] == row['palette_rgba_sha256'], 'Native source pixels or palette differ')
                images[source['file_id']] = image.copy()
            require(source['full_runtime_variant_scope'] == 'unresolved', 'Source inspection closed runtime variants')
            if source['file_id'] != 'kof94.disc-file.398':
                require(source['selector_index'] is None and source['consumer_binding']['state'] == 'full-path-source-only; selection branch unresolved', 'Variant selection was adopted without evidence')
            stored_bytes += len(stored)
            decoded_bytes += len(decoded.data)
    return catalog, old, prior, images, elf, {'new_source_files': len(images), 'stored_bytes': stored_bytes, 'decoded_bytes': decoded_bytes, 'remaining_menu_files': remaining}


def region_checks(report, catalog, old, prior, images):
    previous_checker = module('preserved_menu_region_checker', reference(prior['checker']))
    old_by_id = {t['target_id']: t for t in old['targets']}
    targets = catalog['targets']
    new = targets[len(old['targets']):]
    require(len({t['target_id'] for t in targets}) == len(targets) and [t['target_id'] for t in new] == catalog['new_target_ids'], 'Source target IDs collide or delta differs')
    require(Counter(t['source_file_id'] for t in new) == {'kof94.disc-file.376': 12, 'kof94.disc-file.398': 6, 'kof94.disc-file.405': 12}, 'New physical-region cohort differs')
    sources = {s['file_id']: s for s in catalog['sources']}
    for target in new:
        source = sources[target['source_file_id']]
        surface = source['surface']
        require(target['source_asset_id'] == surface['asset_id'] and target['iso_path'] == source['iso_path'] and
                target['source_pixels_sha256'] == surface['pixels_sha256'] and target['source_palette_rgba_sha256'] == surface['palette_rgba_sha256'], 'Target source binding differs')
        measured, seed_sha, background = previous_checker.bounds(images[target['source_file_id']], target['review_seed_xywh'])
        require(measured == target['bounds_xywh'] and seed_sha == target['review_seed_pixels_sha256'] and background == target['seed_background_rgb'], 'New source bounds differ')
        x, y, w, h = measured
        expected = images[target['source_file_id']].crop((x, y, x + w, y + h))
        with Image.open(reference(target['crop'])) as crop:
            require(crop.mode == 'P' and crop.size == (w, h) and crop.tobytes() == expected.tobytes() and
                    crop.getpalette() == expected.getpalette() and sha(crop.tobytes()) == target['crop_pixels_sha256'], 'Final source crop differs')
        require(target['source_review_state'] == 'agent-verified-source-text' and target['translation_state'] == 'not-started' and
                target['translation'] is None and target['protected_control'] is None and target['previous_poc_label_id'] is None and
                'not an approved edit/background mask' in target['bounds_role'], 'Discovery was promoted to translation or editing')
        if target['reference_source_target_id']:
            base = old_by_id[target['reference_source_target_id']]
            require(base['source_file_id'] == 'kof94.disc-file.375' and all(target[k] == base[k] for k in ('source_text', 'role', 'review_seed_xywh')), 'Variant wording reference differs')
        else:
            require(target['source_file_id'] == 'kof94.disc-file.398', 'Variant lost its base-source reference')
    groups = [{'group_id': 'kof94.menu-spelling.' + sha(text.encode())[:12], 'source_text': text,
               'target_ids': [t['target_id'] for t in targets if t['source_text'] == text]} for text in sorted({t['source_text'] for t in targets})]
    require(groups == catalog['spelling_groups'] and all(t['source_spelling_group'] == 'kof94.menu-spelling.' + sha(t['source_text'].encode())[:12] for t in targets), 'Spelling groups or duplicate links differ')
    prior_spellings = {t['source_text'] for t in old['targets']}
    new_spellings = sorted({t['source_text'] for t in targets} - prior_spellings)
    stats = catalog['statistics'] | {
        'source_files_reviewed': len(sources), 'source_text_regions': len(targets), 'unique_source_spellings': len(groups),
        'previous_poc_regions_reused': sum(t['previous_poc_label_id'] is not None for t in targets),
        'additional_source_regions_catalogued_beyond_poc': sum(t['previous_poc_label_id'] is None for t in targets),
        'new_source_files_catalogued_this_checkpoint': len(images), 'new_source_regions_catalogued_this_checkpoint': len(new),
        'new_source_spellings_this_checkpoint': len(new_spellings), 'same_source_spellings_at_new_locations': sum(t['source_text'] in prior_spellings for t in new),
        'movie_label_regions': sum(t['source_file_id'] == 'kof94.disc-file.398' for t in new),
        'movie_selectable_regions_in_inspected_table': sum(t['choice_binding'] is not None for t in new),
        'movie_group_headings': sum(t['role'] in ('heading', 'group-heading') and t['source_file_id'] == 'kof94.disc-file.398' for t in new)}
    require(stats == catalog['statistics'] and new_spellings == catalog['new_source_spellings'] and
            [stats[k] for k in ('source_text_regions', 'unique_source_spellings', 'new_source_regions_catalogued_this_checkpoint', 'new_source_spellings_this_checkpoint')] == [118, 67, 30, 5], 'Catalogue statistics differ')
    require(all(stats[k] == 0 for k in ('primary_source_transcriptions_unresolved', 'full_runtime_variant_populations_resolved', 'translation_adoptions', 'new_product_builds', 'new_runtime_sessions', 'new_OCR_runs', 'new_test_runs')), 'Unperformed action or scope completion credited')
    review = read(reference(report['visual_review']))
    identities(review)
    producer = module('menu_variant_record_producer', reference(report['producer']))
    require(review['catalog'] == report['catalog'] and review['prior_review'] == prior['visual_review'] and review['prior_validation'] == report['prior_checkpoint_validation'] and
            review['reused_target_ids'] == [t['target_id'] for t in old['targets']] and
            review['new_regions_reviewed'] == [producer.region_review(t) for t in new] and
            review['native_source_previews'] == [sources[file_id]['preview'] for file_id in images] and
            review['crop_review']['regions_inspected'] == 30 and review['crop_review']['cropped_or_adjacent_row_contamination_found'] == 0 and
            review['regions_by_source_file'] == dict(Counter(t['source_file_id'] for t in new)) and review['statistics'] == stats, 'Actual visual-review bindings differ')
    return stats, review


def movie_checks(report, catalog, elf, review):
    probe = module('menu_variant_source_query', reference(report['query_tool']))
    require(set(report['elf_queries']) == {'variant-name-references', 'compiled-index-immediates', 'movie-menu-frame-and-entry',
            'tgs-file-selection-context', 'apparent-index-376-wrapper', 'movie-choice-highlight-helper', 'movie-choice-highlight-helper-tail'}, 'Bounded query cohort differs')
    for item in report['elf_queries'].values():
        saved = read(reference(item))
        reference(saved['decoder'])
        query = saved['query']
        require(saved['producer'] == report['query_tool'] and saved['source_executable'] == report['source_executable'] and
                saved['results'] == probe.run_query(elf, query['command'], query['values']), 'Saved static query replay differs')
    binding = report['movie_menu_static_binding']
    selectors = read(reference(report['selector_table']))
    selector = selectors['entries'][binding['selector_index']]
    name_va = selectors['lookup']['base_va'] + binding['selector_index'] * selectors['lookup']['stride']
    selected = elf.data[elf.offset(name_va, 32):elf.offset(name_va, 32) + 32].split(b'\0')[0].decode('ascii').replace('\\', '/')
    require(binding['selector_index'] == 15 and name_va == binding['selector_name_va'] == 0x450650 and
            selector['file_id'] == binding['file_id'] == 'kof94.disc-file.398' and selector['iso_path'] == '/DATA/' + selected + ';1' == '/DATA/SUB/SUB2/MENU_17.GRC;1', 'Movie selector/source path differs')
    table = read(reference(binding['choice_table']))
    start = elf.offset(table['virtual_address'], 32)
    rows = [list(struct.unpack_from('<4H', elf.data, start + i * 8)) for i in range(4)]
    require(binding['choice_table'] == catalog['movie_choice_table'] and table['virtual_address'] == 0x44bd50 and table['record_stride'] == 8 and
            rows == table['records'] == [[80, 136, 432, 136], [80, 184, 416, 184], [64, 248, 448, 248], [496, 400, 608, 400]] and
            sha(elf.data[start:start + 32]) == table['raw_sha256'] and binding['inspected_input_wrap_domain'] == table['inspected_input_wrap_domain'] == [0, 1, 2, 3] and
            binding['full_writer_domain'] == table['full_writer_domain'] == 'unresolved', 'Movie choice table or domain differs')
    # Exact fixed-revision words anchor the inspected arguments, copies and reads.
    words = {0x276d1c: 0x24040001, 0x276d24: 0x0c0dc098, 0x276d28: 0x2405000f,
             0x276d2c: 0x3c030152, 0x276d34: 0x8c6301c0, 0x276d38: 0x3c020152, 0x276d44: 0xac4333d8,
             0x276c74: 0x24040001, 0x276c78: 0x0c0dc098, 0x276c7c: 0x2405000f,
             0x276c80: 0x3c040152, 0x276c84: 0x3c030152, 0x276c88: 0x8c8401c0, 0x276c90: 0xac6433d8,
             0x276b8c: 0x24060280, 0x276b90: 0x8c4a33d8, 0x276b94: 0x240701c0, 0x276ba8: 0x0c0dbd4c,
             0x276bb4: 0x3c040045, 0x276bb8: 0x90453400, 0x276bbc: 0x2484bd50, 0x276bc0: 0x0c09cd08,
             0x276cc8: 0x28410004, 0x276cdc: 0xa0403400, 0x276cf0: 0x24050003, 0x276cfc: 0xa0453400,
             0x273498: 0x30a200ff, 0x27349c: 0x0002b0c0, 0x2734a0: 0x02b68021,
             0x2734a4: 0x96130000, 0x2734ac: 0x96020004, 0x2734b0: 0x96120002, 0x273550: 0x94450006}
    require(all(struct.unpack_from('<I', elf.data, elf.offset(va, 4))[0] == word for va, word in words.items()), 'Movie source-code observation differs')
    expected_binding = {'entry': 0x276d10, 'entry_load_call': 0x276d24, 'frame': 0x276b30, 'frame_reload_call': 0x276c78,
                        'load_function': 0x370260, 'loaded_source_slot': 0x15201c0, 'frame_source_slot': 0x15233d8,
                        'surface_submission_call': 0x276ba8, 'primitive_function': 0x36f530, 'surface_dimensions': [640, 448],
                        'highlight_call': 0x276bc0, 'highlight_helper': 0x273420, 'choice_index_slot': 0x1523400}
    require(all(binding[k] == value for k, value in expected_binding.items()) and table['choice_index_source'] == binding['choice_index_slot'] and
            table['highlight_builder'] == binding['highlight_helper'], 'Movie code/binding conversion differs')
    source = next(s for s in catalog['sources'] if s['file_id'] == binding['file_id'])
    require(source['selector_index'] == binding['selector_index'] and source['format_state'] == 'common_primitive_source_candidate' and
            source['consumer_binding'] == {'state': 'bounded-static-movie-selector-and-frame', 'selector': binding['selector_index'],
                'entry': binding['entry'], 'load_call': binding['entry_load_call'], 'frame': binding['frame'],
                'reload_call': binding['frame_reload_call'], 'submission_call': binding['surface_submission_call'],
                'primitive': binding['primitive_function']}, 'Catalog movie consumer binding differs')
    movie = [t for t in catalog['targets'] if t['source_file_id'] == binding['file_id']]
    require([t['source_text'] for t in movie] == review['movie_review']['wordings'] == ['MOVIE SELECT', 'THE HISTORY OF KOF', 'SECTION "OROCHI"', 'SECTION "NESTS"', '94RE-BOUT OPENING', 'EXIT'] and
            [t['role'] for t in movie] == ['heading', 'group-heading'] + ['menu-label'] * 4 and all(t['choice_binding'] is None for t in movie[:2]) and
            review['movie_review']['heading_target_ids'] == [t['target_id'] for t in movie[:2]] and
            review['movie_review']['choice_target_ids'] == [t['target_id'] for t in movie[2:]] and review['movie_review']['directly_inspected'], 'Movie headings, choices or quotation review differ')
    for index, target in enumerate(movie[2:]):
        require(target['choice_binding'] == {'choice_index': index, 'source_table_record': rows[index], 'evidence': binding['choice_table']}, 'Movie choice-to-label binding differs')
        x, y, w, h = target['bounds_xywh']
        require(rows[index][0] <= x < x + w <= rows[index][2] and y == rows[index][1] == rows[index][3], 'Movie source row/choice geometry differs')
    require(all('no stored character-code identity' in t['transcription_note'] for t in movie[2:4]), 'Quotation art was promoted to byte encoding')
    immediate_rows = read(reference(report['elf_queries']['compiled-index-immediates']))['results']
    for item in report['variant_selection_assessments']:
        require(item['state'] == 'selection-branch-unresolved' and item['selection_evidence_adopted'] is False and
                any(r['address'] == item['numeric_candidate_va'] and r['immediate'] == int(item['file_id'].rsplit('.', 1)[1]) for r in immediate_rows), 'Numeric candidate was promoted to file selection')
    require({r['file_id'] for r in report['variant_selection_assessments']} == {'kof94.disc-file.376', 'kof94.disc-file.405'}, 'Unresolved variant cohort differs')
    return {'query_replays': len(report['elf_queries']), 'movie_source_regions': len(movie), 'movie_choices': len(rows), 'source_only_variant_files': 2}


def verify_evidence(report):
    catalog, old, prior, images, elf, source = catalog_checks(report)
    stats, review = region_checks(report, catalog, old, prior, images)
    consumers = movie_checks(report, catalog, elf, review)
    expected = stats | {'previous_source_regions_reused': len(old['targets']),
                        'protected_button_symbols_preserved': sum(t['protected_control'] is not None for t in catalog['targets']),
                        'menu_filename_candidates': 17, 'remaining_menu_files_outside_catalog': len(source['remaining_menu_files']), 'source_only_variant_files': 2}
    require(report['statistics'] == expected and report['population'] == catalog['population'] | {
            'GRC_content_consumer_unresolved': 52, 'existing_menu_source_scope_rows_unresolved': 10, 'source_review_does_not_close_runtime_population': True} and
            report['population']['whole_game_translation_unit_denominator'] is None, 'Source discovery closed broader scope')
    kept = preservation()
    require(kept['preserved_files'] == report['preservation']['files'] and kept['archived_documents'] == 7, 'Preservation denominator differs')
    return {'schema_version': 1, 'state': 'passed', 'report': ref(BASE / 'record.json'), 'checker': ref(Path(__file__)),
            'catalog': report['catalog'], 'statistics': report['statistics'], 'source': source, 'consumers': consumers,
            'prior_validation_reused': report['prior_checkpoint_validation'], 'preservation': kept, 'new_test_runs': 0, 'new_runtime_sessions': 0}


def verify_documents(report, validation):
    identities(report)
    require(validation['state'] == 'passed' and validation['report'] == ref(BASE / 'record.json') and
            validation['checker'] == report['checker'] == ref(Path(__file__)), 'Current evidence validation differs')
    writer = module('menu_variant_document_projection', reference(report['document_update_tool']))
    expected = writer.project(report, validation)
    plan = read(BASE / 'document-write-plan.json')
    require(set(expected) == set(writer.WRITES) and len(expected) == len(plan['writes']) == 7 and
            {r['path'] for r in plan['writes']} == set(expected) and plan['record'] == validation['report'] and
            plan['validation'] == ref(BASE / 'validation.json') and plan['document_update_tool'] == report['document_update_tool'] and
            plan['previous_documents'] == report['preservation']['previous_documents'], 'Seven-document write plan differs')
    archive = {r['path']: r for r in read(reference(plan['previous_documents']))['files']}
    documents, checked_links = [], 0
    for item in plan['writes']:
        name = item['path']
        final = expected[name].encode()
        require(reference(item['projection']).read_bytes() == final and (ROOT / name).read_bytes() == final and ref(name) == item['after'] and
                item['before'] == {k: archive[name][k] for k in ('path', 'size_bytes', 'sha256')} and item['before_mtime_ns'] == archive[name]['mtime_ns'], 'Final document or immutable pre-image differs: ' + name)
        documents.append(ref(name))
        if name.endswith('.md'):
            links = set(re.findall(r'\[[^\]]*\]\(([^)]+)\)', expected[name]))
            if name != 'docs/translation-targets.md':
                links -= set(re.findall(r'\[[^\]]*\]\(([^)]+)\)', writer.archived(name)))
            for link in links:
                if '://' in link or link.startswith('#'):
                    continue
                require((ROOT / name).parent.joinpath(link.split('#', 1)[0]).resolve().is_file(), 'Projected document link missing: ' + link)
                checked_links += 1
    catalog = read(reference(report['catalog']))
    index = read(ROOT / 'docs/translation-targets.json')
    text = read(ROOT / 'docs/text-map.json')
    scope = read(ROOT / 'docs/scope-status.json')
    require(index['authoritative_catalog'] == report['catalog'] and index['targets'] == catalog['targets'] and index['sources'] == catalog['sources'] and
            index['spelling_groups'] == catalog['spelling_groups'] and index['pending_source_files'] == report['menu_filename_population']['source_files_outside_catalog'] and
            index['product_build_input'] is False and text['population']['value'] is None and
            text['independent_audit']['resource_counts']['GRC_content_unresolved'] == 52 and
            text['independent_audit']['resource_counts']['GRC_menu_source_checkpoint']['scope_rows_unresolved'] == 10 and
            next(s for s in scope['steps'] if s['id'] == 'graphics-and-containers')['menu_text_targets_checkpoint']['catalog'] == report['catalog'] and
            scope['next_action'] == report['next_action'], 'Current source index or unresolved scope differs')
    require(read(BASE / 'promotion.json')['write_plan'] == ref(BASE / 'document-write-plan.json') and
            read(BASE / 'promotion.json')['documents'] == documents, 'Final promotion identities differ')
    return {'schema_version': 1, 'state': 'passed', 'record': ref(BASE / 'record.json'), 'validation': ref(BASE / 'validation.json'),
            'checker': ref(Path(__file__)), 'write_plan': ref(BASE / 'document-write-plan.json'), 'documents': documents,
            'document_writes': len(documents), 'source_index_regions': len(index['targets']), 'source_index_spellings': len(index['spelling_groups']), 'projected_links_checked': checked_links}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--documents', action='store_true')
    parser.add_argument('--final', action='store_true', help='Verify documents and all preserved pre-checkpoint files after final writes')
    args = parser.parse_args()
    report = read(BASE / 'record.json')
    if args.documents or args.final:
        result = verify_documents(report, read(BASE / 'validation.json'))
        freeze(BASE / 'documents-validation.json', result)
        if args.final:
            kept = preservation()
            freeze(BASE / 'final-preservation.json', {'schema_version': 1, 'state': 'passed', 'after_final_document_writes': True,
                   'record': ref(BASE / 'record.json'), 'validation': ref(BASE / 'validation.json'),
                   'document_validation': ref(BASE / 'documents-validation.json'), 'checker': ref(Path(__file__)),
                   'preservation': kept, 'current_documents': result['documents']})
            print({'state': 'passed', 'document_writes': result['document_writes'], 'source_regions': result['source_index_regions'], 'preserved_files': kept['preserved_files']})
        else:
            print({'state': 'passed', 'document_writes': result['document_writes'], 'source_regions': result['source_index_regions']})
    else:
        result = verify_evidence(report)
        freeze(BASE / 'validation.json', result)
        print({'state': 'passed', 'source_regions': result['statistics']['source_text_regions'], 'source_spellings': result['statistics']['unique_source_spellings'], 'preserved_files': result['preservation']['preserved_files']})


if __name__ == '__main__':
    main()
