#!/usr/bin/env python3
"""Verify the fixed FIRST-backed fill and bounded original menu-refresh evidence."""

import argparse
import configparser
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import struct
import subprocess
import sys
import zipfile

ROOT = next(p for p in Path(__file__).resolve().parents if (p / 'config/source-profile.json').is_file())
BASE = ROOT / 'work/scope/working-palette-writers-2026-11-16'
REPORT = BASE / 'record.json'
DOCUMENTS = ('README.md', 'docs/scope-status.json', 'docs/text-map.json', 'docs/whole-game-scope.md', 'docs/session-handoff-2026-11-16.md')
sys.path.insert(0, str(ROOT / 'tools'))
from disc import identity
from grc import decompress


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read(path):
    return json.loads(path.read_text())


def ref(path):
    path = Path(path)
    if not path.is_absolute():
        path = ROOT / path
    return {'path': str(path.relative_to(ROOT)), **identity(path)}


def reference(item):
    path = ROOT / item['path']
    require(ref(path) == item, 'Artifact identity differs: ' + item['path'])
    return path


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    value = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(value)
    return value


def freeze(path, value):
    encoded = (json.dumps(value, ensure_ascii=False, indent=2) + '\n').encode()
    if path.exists():
        require(path.read_bytes() == encoded, 'Existing verification differs; retain it')
    else:
        with path.open('xb') as stream:
            stream.write(encoded)


def preservation(report):
    manifest = read(reference(report['preservation']['manifest']))
    require(len(manifest['files']) == report['preservation']['files'] == 11329, 'Prior file population differs')
    for item in manifest['files']:
        path = ROOT / item['path']
        require(identity(path) == {k: item[k] for k in ('size_bytes', 'sha256')}, 'Prior bytes differ: ' + item['path'])
        require(path.stat().st_mtime_ns == item['mtime_ns'], 'Prior mtime differs: ' + item['path'])
    archive = read(reference(report['preservation']['document_archive']))
    require({r['path'] for r in archive['files']} == set(DOCUMENTS), 'Document archive population differs')
    for item in archive['files']:
        require(identity(ROOT / item['archive_path']) == {k: item[k] for k in ('size_bytes', 'sha256')}, 'Archived document bytes differ')
    index = read(reference(report['preservation']['git_index']))
    path = ROOT / index['path']
    require(identity(path) == {k: index[k] for k in ('size_bytes', 'sha256')}
            and path.stat().st_mtime_ns == index['mtime_ns'], 'Git index changed')
    staged = subprocess.run(['git', '--no-optional-locks', 'ls-files', '--stage'], cwd=ROOT, capture_output=True, check=True).stdout
    require(staged == reference(report['preservation']['git_staging']).read_bytes(), 'Git staging changed')
    return {'files': len(manifest['files']), 'archived_documents': len(archive['files']), 'git_index_sha256': index['sha256']}


def source_and_static(report, analysis):
    init = read(reference(report['initialization']))
    old = read(reference(report['prior_source_checkpoint']))
    require(init['prior_checkpoint'] == report['prior_source_checkpoint'] and init['source_image'] == old['source_image'] == report['source_image']
            and init['source_asset'] == old['source_asset'] == report['source_asset'], 'Source/checkpoint applicability differs')
    source = read(reference(init['source_preparation']))
    executable = analysis.Executable(reference(report['cache']).read_bytes())
    require(report['cache'] == init['elf'] == source['elf'] and analysis.sha(executable.data) == report['source_asset']['sha256']
            == '3ad96d47556cfb32982e7fa04413d93316133f86de402c9550a41653e9daad08', 'ELF revision differs')
    decoded = reference(init['decoded_source']).read_bytes()
    require(init['decoded_source'] == source['artifacts']['decoded'] and len(decoded) == 1005432, 'FIRST output identity/extent differs')
    with (ROOT / source['source_image_path']).open('rb') as stream:
        stream.seek(source['file']['offset_bytes'])
        stored = stream.read(source['file']['size_bytes'])
    require(source['file']['iso_path'] == '/DATA/BASE/FIRST.GRC;1' and analysis.sha(stored) == source['file']['sha256']
            and decompress(stored, limit=0x200000).data == decoded, 'Live FIRST source/output differs')
    before = reference(init['pre_writer_working']).read_bytes()
    with zipfile.ZipFile(reference(init['before_state'])) as archive:
        ee = archive.read('eeMemory.bin')
    require(before == ee[analysis.WORKING:analysis.WORKING + analysis.SIZE] and not any(before)
            and init['before_ee_sha256'] == analysis.sha(ee) and not any(ee[analysis.FIRST:analysis.FIRST + analysis.FIRST_SIZE]), 'Pre-writer source boundary differs')
    model, bindings = analysis.default_model(executable, decoded, before)
    require(reference(init['initial_model']).read_bytes() == model and init['bindings'] == bindings
            and init['slot_map'] == list(analysis.source_bytes(executable, analysis.SLOT_MAP, 32)), 'Initializer model/bindings differ')
    machine = module('fixed_working_fill_machine', reference(init['machine']))
    calculated, audit = machine.run(executable, decoded, before, init['machine_audit']['code_guards'])
    require(calculated == model and audit == init['machine_audit'] and audit['nested_helper_calls'] == 64
            and audit['unique_written_bytes'] == 3840 and audit['source_read_bytes'] == 3840, 'Independent fixed fill replay differs')
    require(audit['untouched_offsets'] == [i for block in range(128) for i in (block * 32, block * 32 + 1)], 'Skipped heads differ')
    require(init['runtime_guards'] == analysis.guards(executable), 'Runtime guard identities differ')
    start, end = struct.unpack_from('<II', decoded)
    require(all(start <= b['decoded_file_offset'] and b['decoded_file_offset'] + 64 <= end for b in bindings), 'Copy source exceeds FIRST header-bounded palette span')
    require(init['statistics'] == {'working_span_bytes': 4096, 'working_slots': 32, 'source_table_indices': 27,
            'distinct_playable_characters_claimed': None, 'presets_per_slot': 2, 'copied_blocks': 128,
            'copied_bytes': 3840, 'skipped_bytes': 256, 'helper_calls': 64}, 'Initializer denominator differs')
    queries = report['queries']['new'] + report['queries']['reused']
    require(report['query_counts'] == {'new': 19, 'reused': 3, 'total': 22} and len(queries) == 22, 'Query population differs')
    for item in queries:
        query = read(reference(item))
        require(query['source_asset'] == report['source_asset'] and query['source_image'] == report['source_image'], 'Query source identity differs')
        require(analysis.replay_query(executable, query['query']) == query['results'], 'Bounded ELF query replay differs')
    for call, target in ((0x2C3038, 0x216AC0), (0x216B04, 0x298730), (0x216B3C, 0x21E350),
                         (0x2166A8, 0x2167F0), (0x2166D4, 0x216960), (0x215FD8, 0x2167F0),
                         (0x216140, 0x2167F0), (0x215FF4, 0x216960), (0x21615C, 0x216960),
                         (0x216798, 0x298820), (0x2167A4, 0x216960), (0x2167BC, 0x2167F0),
                         (0x26DC4C, 0x125980), (0x26DD7C, 0x125980)):
        word = struct.unpack('<I', analysis.source_bytes(executable, call, 4))[0]
        require(word >> 26 == 3 and (word & 0x3FFFFFF) << 2 == target, 'Fixed call binding differs')
    require(struct.unpack('<I', analysis.source_bytes(executable, 0x215D40, 4))[0] == 0xA4A80000
            and struct.unpack('<I', analysis.source_bytes(executable, 0x2988BC, 4))[0] == 0xA4830000, 'Working-word writer differs')
    link = report['static_link']
    require(link['working_base_va'] == analysis.WORKING and link['working_span_bytes'] == analysis.SIZE
            and link['fill_routine_va'] == 0x216AC0 and link['block_copy_routine_va'] == 0x298730
            and link['component_word_store_va'] == 0x215D40 and link['select_store_va'] == 0x2988BC
            and link['source_pointer_slot_va'] == 0xC00568 and link['ui_palette_pointer_slot_va'] == 0x15233D8,
            'Static projection differs from fixed boundaries')
    return init, executable, decoded, model


def states(report, analysis, executable, decoded, model):
    observations = report['observations']
    review = read(reference(report['visual_review']))
    require(len(observations) == len(review['scenes']) == 16 and review['state'] == 'agent-visual-observations-recorded', 'New scene/review population differs')
    fresh = []
    for i, row in enumerate(observations):
        capture = read(reference(row['comparison_record']))
        require(row['state'] == capture['state'] and row['screenshot'] == capture['screenshot']
                and row['scene_id'] == capture['scene_id'] == review['scenes'][i]['scene_id']
                and row['visual_observation'] == review['scenes'][i]['observation'], 'Capture/review binding differs')
        with zipfile.ZipFile(reference(capture['state'])) as archive:
            ee, png = archive.read('eeMemory.bin'), archive.read('Screenshot.png')
        require(reference(capture['screenshot']).read_bytes() == png == reference(review['scenes'][i]['screenshot']).read_bytes(), 'New screenshot differs')
        derived = analysis.analyze_state(executable, ee, decoded, model)
        require(derived == capture['analysis'] and derived['ee_memory_sha256'] == capture['ee_memory_sha256'], 'Collected RAM derivation differs')
        expected = bytearray(model)
        if 4 <= i <= 12:
            struct.pack_into('<H', expected, 2, 0x55A3)
        working = ee[analysis.WORKING:analysis.WORKING + analysis.SIZE]
        require(reference(capture['working_palette']).read_bytes() == working == expected, 'Whole new working palette differs')
        require(reference(capture['first_memory']).read_bytes() == ee[analysis.FIRST:analysis.FIRST + analysis.FIRST_SIZE]
                and derived['first_output_whole_match'] and derived['fields']['default_source_pointer'] == 0xC006C0,
                'Full new FIRST source differs')
        require(reference(capture['pointer_slots']).read_bytes() == ee[0xC00560:0xC005A0]
                and reference(capture['compiled_first_row']).read_bytes() == ee[0x4473D0:0x4473F0], 'Collected source metadata differs')
        require(all(g['match'] for g in derived['guards']), 'Runtime code/data guard differs')
        target = capture['background_status']['target']
        require(target['hidden'] and not target['active'] and not any(w.get('kCGWindowIsOnscreen', False) for w in target['windows']), 'Capture was not hidden/inactive')
        require(capture['evidence_class'] == 'original-main-menu-save-restored-once-followed-by-normal-input', 'New route origin differs')
        ui = derived['menu_palette']
        if ui is not None:
            require(ui['matching_cells'] == ui['cell_count'] == 63 and ui['selected_swatch_match'], 'Menu palette/swatch differs')
            require(derived['fields']['packed_word_RGB'] == [derived['fields'][c] for c in ('R', 'G', 'B')], 'Selected RGB differs from working word')
        fresh.append(derived)
    require(fresh[6]['fields']['character_id'] == 1 and fresh[7]['fields']['character_id'] == fresh[11]['fields']['character_id'] == 0
            and fresh[11]['fields']['R'] == 21 and fresh[13]['fields']['R'] == 20, 'Character/re-entry/reset branch differs')
    require(report['resumable_state'] == observations[-1]['state'] and fresh[-1]['fields']['dispatch_callback'] == 0x277260, 'Final MAIN MENU differs')
    reused = read(reference(report['reused_observations']))['observations']
    require(len(reused) == 31, 'Reused state population differs')
    previous = [(report['prior_source_checkpoint'], report['prior_source_validation']),
                (report['prior_color_checkpoint'], report['prior_color_validation'])]
    old_rows = []
    for checkpoint, validation in previous:
        old = read(reference(checkpoint))
        old_result = read(reference(validation))
        require(old_result['state'] == 'passed' and old_result['report'] == checkpoint, 'Prior passing result differs')
        old_rows.extend((checkpoint, r) for r in old['observations'])
    for i, (row, (checkpoint, old_row)) in enumerate(zip(reused, old_rows)):
        require(row['checkpoint'] == checkpoint and row['scene_id'] == old_row['scene_id']
                and row['comparison_record'] == old_row['comparison_record'], 'Reused route binding differs')
        capture = read(reference(row['comparison_record']))
        require(row['state'] == capture['state'] and row['screenshot'] == capture['screenshot']
                and row['original_evidence_class'] == capture['evidence_class'], 'Reused capture identity differs')
        with zipfile.ZipFile(reference(row['state'])) as archive:
            ee = archive.read('eeMemory.bin')
        derived = analysis.analyze_state(executable, ee, decoded, model)
        require(derived == row['derived'], 'Reused RAM derivation differs')
        if i < 2:
            require(derived['working_palette_all_zero'] and not any(ee[analysis.FIRST:analysis.FIRST + analysis.FIRST_SIZE]), 'Reused pre-fill boundary differs')
        else:
            expected = bytearray(model)
            if row['scene_id'] in ('06-red-edited', '07-green-edited', '08-blue-edited') and i >= 11:
                value = {'06-red-edited': 0x55A3, '07-green-edited': 0x55C3, '08-blue-edited': 0x55C4}[row['scene_id']]
                struct.pack_into('<H', expected, 2, value)
            require(ee[analysis.WORKING:analysis.WORKING + analysis.SIZE] == expected and derived['first_output_whole_match'], 'Reused full palette/source differs')
        require(i == 0 or all(g['match'] for g in derived['guards']), 'Reused loaded ELF guard differs')
        ui = derived['menu_palette']
        require(ui is None or (ui['matching_cells'] == 63 and ui['selected_swatch_match']), 'Reused menu palette differs')
    return fresh, reused


def runtime_checks(report):
    runtime = report['runtime']
    launch = read(reference(runtime['launch']))
    stop = read(reference(runtime['stop']))
    require(not launch['fresh_boot'] and launch['savestate_loads'] == 1 and launch['memory_interventions'] == 0,
            'New session origin/intervention differs')
    old = read(reference(report['prior_source_checkpoint']))
    require(launch['statefile_load'] == old['resumable_state'] and launch['artifact']['sha256'] == report['source_image']['sha256'],
            'Restored state/artifact differs')
    settings = configparser.ConfigParser(interpolation=None)
    settings.read(reference(runtime['configuration']))
    require(not settings.getboolean('UI', 'StartPaused') and not settings.getboolean('UI', 'StartFullscreen')
            and not settings.getboolean('UI', 'PauseOnFocusLoss') and settings.getboolean('SPU2/Output', 'OutputMuted'), 'Isolated settings differ')
    for name, key in (('Circle', 'F10'), ('Cross', 'F11'), ('Square', 'F12'), ('Triangle', 'F13')):
        require(settings['Pad1'][name] == 'Keyboard/' + key, 'PID input binding differs')
    require(launch['background_environment'] == {'QT_MAC_DISABLE_FOREGROUND_APPLICATION_TRANSFORM': '1', 'QT_MAC_SET_RAISE_PROCESS': '0'},
            'Background environment differs')
    require(reference(launch['swift_source']).read_bytes() == (ROOT / 'tools/pcsx2_background.swift').read_bytes()
            and reference(launch['runtime_helper']).read_bytes() == (ROOT / 'tools/pcsx2_runtime_background.py').read_bytes(), 'Preserved background helper bytes differ')
    reference(launch['input_helper'])
    reference(runtime['configuration_check'])
    events = [json.loads(line) for line in reference(runtime['background_events']).read_text().splitlines()]
    exits = [e for e in events if e['event'] == 'exit']
    require(len(exits) == 1 and exits[0] == stop['supervisor_exit_event'] and exits[0]['exit_code'] == exits[0]['focus_violations'] == 0,
            'Supervisor exit/focus evidence differs')
    require(exits[0]['hide_failures'] == sum(e['event'] == 'hide' and not e['succeeded'] for e in events), 'Native hide failure count differs')
    route = [json.loads(line) for line in reference(runtime['route']).read_text().splitlines()]
    require(route[0]['action'] == 'original-saved-main-menu-loaded' and route[0]['savestate_loads'] == 1
            and route[0]['statefile_load'] == launch['statefile_load'], 'Route origin differs')
    inputs = [e['result'] for e in route if e['action'] == 'background-keyboard-input']
    require(len(inputs) == stop['input_batches'] == 85 and len([e for e in route if e['action'] == 'capture-paused-state']) == 16,
            'Input/capture event population differs')
    require(all(not e['pcsx2_became_active'] and e['foreground_before']['pid'] != stop['child_pid']
                and e['foreground_after']['pid'] != stop['child_pid'] for e in inputs), 'Target activation during input')
    source_preserved = all(e['foreground_before']['input_source'] == e['foreground_after']['input_source'] for e in inputs)
    changed_foreground = sum(e['foreground_before']['pid'] != e['foreground_after']['pid'] for e in inputs)
    require(source_preserved == stop['all_input_sources_preserved_per_batch'] and source_preserved
            and changed_foreground == stop['foreground_pid_changes_during_input_batches'], 'Actual foreground/input-source counts differ')
    checks = [e for e in route if e['action'] == 'bounded-state-check']
    require(len(checks) == 15 and all(e['passed'] and e['actual'] == e['expected'] for e in checks), 'A planned input outcome failed')
    require(stop['state'] == 'stopped_cleanly' and stop['processes_after'] == {'supervisor': '', 'child': ''}, 'Recorded termination differs')
    boot = reference(runtime['boot_log']).read_text()
    require('E74F7C39' in boot and 'Metal' in boot and 'Found 1 game patches' in boot
            and 'limit24BitDepth to [mode=2]' in boot and 'PCSX2 v2.8.2' in boot, 'Runtime profile/log differs')
    observed = report['observed_runtime']
    require(not observed['fresh_boot'] and observed['savestate_loads'] == 1 and observed['supervisor_focus_samples'] == exits[0]['focus_samples'] == 4944
            and observed['observed_PCSX2_activations'] == 0 and observed['native_hide_failures'] == exits[0]['hide_failures'] == 11
            and observed['input_batches'] == 85 and observed['capture_hidden_checks'] == stop['capture_hidden_checks'] == 16
            and observed['screenshot_count'] == 16 and observed['stopped_cleanly']
            and observed['all_input_sources_preserved_per_batch'] == source_preserved
            and observed['foreground_pid_changes_during_input_batches'] == changed_foreground, 'Runtime projection differs')


def document_semantics(report, validation, updates):
    require(set(updates) == set(DOCUMENTS), 'Current document population differs')
    scope = json.loads(updates['docs/scope-status.json'])
    text = json.loads(updates['docs/text-map.json'])
    old_scope = read(BASE / 'baseline-documents/docs/scope-status.json')
    old_text = read(BASE / 'baseline-documents/docs/text-map.json')
    require(scope['work_policy'] == old_scope['work_policy'] and scope['next_action'] == report['next_action'], 'Work policy/next action differs')
    require(text['population'] == old_text['population'] and text['population']['value'] is None
            and text['dialogue_scope'] == old_text['dialogue_scope'], 'Translation denominator or adopted dialogue changed')
    counts = text['independent_audit']['resource_counts']
    require(counts['GRC_content_unresolved'] == 52 and counts['GRC_menu_source_checkpoint'] == old_text['independent_audit']['resource_counts']['GRC_menu_source_checkpoint'],
            'Unresolved source/menu populations changed')
    graphics = next(s for s in scope['steps'] if s['id'] == 'graphics-and-containers')
    checkpoint = graphics['working_palette_writers_checkpoint']
    require(checkpoint['record'] == str(REPORT.relative_to(ROOT)) and checkpoint['record_sha256'] == validation['report']['sha256']
            and checkpoint['statistics'] == report['statistics'] and checkpoint['runtime_observations'] == report['observed_runtime']
            and graphics['next_action'] == report['next_action'] and graphics['active_runtime_checker'] == str(Path(__file__).relative_to(ROOT)),
            'Current checkpoint projection differs')
    require(scope['validation']['automated_tests'].startswith('Reused prior 61-test passing evidence; no new test run'), 'Historical tests presented as a new run')
    for name in ('README.md', 'docs/whole-game-scope.md', 'docs/session-handoff-2026-11-16.md'):
        require('4,096' in updates[name] and 'FIRST.GRC' in updates[name] and 'Select' in updates[name], 'Current prose omits established boundaries')
    handoff = updates['docs/session-handoff-2026-11-16.md']
    require('0x0026DBB0' in handoff and 'null' in handoff and '52' in handoff and 'pcsx2_runtime_background.py' in handoff
            and '11회' in handoff and '51297' in handoff and '51342' in handoff, 'Current handoff omits next scope or actual runtime limits')


def verify_evidence(report):
    require(report['schema_version'] == 1 and report['record_id'] == 'kof94.working-palette-writers.2026-11-16'
            and report['state'] == 'bounded_working_palette_initialization_and_menu_refresh_checkpoint_complete', 'Unknown checkpoint schema/state')
    require(reference(report['checker']) == Path(__file__).resolve(), 'Checker identity differs')
    for item in report['tools'].values():
        reference(item)
    reference(report['document_update_tool'])
    reference(report['gallery'])
    preserved = preservation(report)
    analysis = module('working_palette_analysis', reference(report['tools']['analysis.py']))
    init, executable, decoded, model = source_and_static(report, analysis)
    fresh, reused = states(report, analysis, executable, decoded, model)
    runtime_checks(report)
    expected_stats = {**init['statistics'], 'new_captured_states': 16, 'new_fresh_boots': 0, 'new_state_loads': 1,
                      'reused_original_boot_states': 11, 'reused_color_states': 20, 'reused_states_total': 31,
                      'new_eligible_menu_states': sum(v['menu_palette'] is not None for v in fresh),
                      'reused_eligible_menu_states': sum(r['derived']['menu_palette'] is not None for r in reused),
                      'menu_cells_per_eligible_state': 63, 'runtime_code_guards_per_loaded_state': 10,
                      'runtime_data_guards_per_loaded_state': 5, 'static_interpreted_instructions': init['machine_audit']['interpreted_instructions'],
                      'sampled_new_characters': [0, 1], 'same_session_edited_snapshots': 9}
    require(report['statistics'] == expected_stats, 'Statistics differ from evidence')
    findings = report['findings']
    require(findings['initial_fill']['before_state'] == init['before_state'] and findings['initial_fill']['after_state'] == reused[2]['state'], 'Initial boundary references differ')
    require(findings['one_edit']['before_word'] == fresh[3]['fields']['color_word'] == 0xD1A3
            and findings['one_edit']['edited_word'] == fresh[4]['fields']['color_word'] == 0x55A3
            and all(v['default_differences'] == [{'offset': 3, 'address_va': 0x50F023, 'default_u8': 0xD1, 'current_u8': 0x55}]
                    for v in fresh[4:13]), 'Single-word edit/retention finding differs')
    require(findings['same_session_retention']['memory_card_persistence'] == 'unresolved'
            and findings['menu_refresh']['GS_CLUT_and_final_colors'] == 'unresolved', 'Unobserved persistence/rendering promoted')
    tests = report['automated_tests']
    require(tests['state'] == 'reused-prior-passing-evidence' and tests['prior_tests_passed'] == 61 and tests['new_test_runs'] == tests['new_tests'] == 0
            and re.search(r'\nRan 61 tests in .*\n\nOK\s*$', reference(tests['prior_log']).read_text()) is not None, 'Prior test evidence/scope differs')
    population = report['population']
    require(population['GRC_content_consumer_unresolved'] == 52 and population['existing_menu_source_scope_rows_unresolved'] == 10
            and population['whole_game_translation_unit_denominator'] is None and population['translation_units_added'] == 0
            and population['source_files_added'] == population['content_classifications_added'] == 0, 'Population scope changed')
    require(report['product_effect'] == {'source_images_modified': False, 'product_builds_added': 0, 'existing_evidence_modified': False,
            'translation_adoptions_added': 0, 'OCR_runs_added': 0, 'memory_interventions': 0, 'forced_routine_calls': 0}, 'Product effects differ')
    result = {'schema_version': 1, 'state': 'passed', 'record_id': 'kof94.working-palette-writers-validation.2026-11-16',
              'report': ref(REPORT), 'checker': ref(Path(__file__)), 'preservation': preserved,
              'statistics': expected_stats, 'query_replays': 22, 'runtime': report['observed_runtime'],
              'prior_tests_passed_reused': 61, 'new_test_runs': 0, 'new_tests': 0,
              'whole_game_translation_unit_denominator': None, 'GRC_content_unresolved': 52,
              'existing_menu_source_scope_rows_unresolved': 10, 'claim_limit': report['claim_limit']}
    updater = module('working_palette_document_projection', reference(report['document_update_tool']))
    document_semantics(report, result, updater.project(report, result))
    return result


def verify_documents(report):
    validation = read(BASE / 'validation.json')
    require(validation['state'] == 'passed' and validation['report'] == ref(REPORT)
            and validation['checker'] == ref(Path(__file__)), 'Canonical evidence was not validated')
    updater = module('working_palette_current_documents', reference(report['document_update_tool']))
    updates = updater.project(report, validation)
    document_semantics(report, validation, updates)
    for name, expected in updates.items():
        require((ROOT / name).read_text() == expected, 'Final document differs: ' + name)
    plan = read(BASE / 'document-write-plan.json')
    require(plan['record'] == ref(REPORT) and plan['validation'] == ref(BASE / 'validation.json'), 'Document write plan baseline differs')
    for item in plan['writes']:
        require(ref(item['path']) == item['after'] and reference(item['projection']).read_bytes() == (ROOT / item['path']).read_bytes(), 'Final projected bytes differ')
    return {'schema_version': 1, 'state': 'passed', 'record_id': 'kof94.working-palette-current-documents-validation.2026-11-16',
            'report': ref(REPORT), 'evidence_validation': ref(BASE / 'validation.json'), 'checker': ref(Path(__file__)),
            'document_update_tool': report['document_update_tool'], 'documents_verified': [ref(name) for name in DOCUMENTS],
            'archived_previous_documents': report['preservation']['document_archive'], 'write_plan': ref(BASE / 'document-write-plan.json'),
            'whole_game_translation_unit_denominator': None, 'GRC_content_unresolved': 52,
            'existing_menu_source_scope_rows_unresolved': 10, 'claim_limit': report['claim_limit']}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--documents', action='store_true')
    args = parser.parse_args()
    report = read(REPORT)
    result = verify_documents(report) if args.documents else verify_evidence(report)
    freeze(BASE / ('documents-validation.json' if args.documents else 'validation.json'), result)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
