#!/usr/bin/env python3
"""Replay immutable FIRST.GRC source/boundary evidence and current projections."""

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
BASE = ROOT / 'work/scope/default-palette-source-2026-11-16'
REPORT = str((BASE / 'record.json').relative_to(ROOT))
sys.path.insert(0, str(ROOT / 'tools'))
from disc import extent, identity, open_disc
from grc import decompress

TOP_FIELDS = set('''schema_version record_id checkpoint_date created_utc state claim claim_limit source_image source_asset cache
source_preparation source_file static_link producer_audit runtime_code_guards runtime_data_guards elf_queries query_counts
observations historical_color_checkpoint historical_color_validation historical_color_reverification historical_source_observations
word_bindings historical_reset_finding source_statistics boundary runtime observed_runtime visual_review preservation automated_tests
population product_effect checker validation_record document_validation_record gallery resumable_state next_action artifact_identities'''.split())


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read(path):
    return json.loads(path.read_text())


def ref(path):
    path = path if isinstance(path, Path) else ROOT / path
    return {'path': str(path.relative_to(ROOT)), **identity(path)}


def reference(item):
    path = ROOT / item['path']
    actual = identity(path)
    require(actual['sha256'] == item['sha256'] and actual['size_bytes'] == item['size_bytes'], 'Artifact changed: ' + item['path'])
    return path


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    value = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(value)
    return value


def freeze(path, value):
    data = (json.dumps(value, ensure_ascii=False, indent=2) + '\n').encode()
    if path.exists():
        require(path.read_bytes() == data, 'Existing verification differs; preserve it')
    else:
        with path.open('xb') as stream:
            stream.write(data)


def preservation(report):
    old = read(reference(report['preservation']['manifest']))
    require(len(old['files']) == report['preservation']['files'] == 11181, 'Preservation population differs')
    for item in old['files']:
        path = reference(item)
        require(path.stat().st_mtime_ns == item['mtime_ns'], 'Prior mtime changed: ' + item['path'])
    archive = read(reference(report['preservation']['document_archive']))
    require(len(archive['files']) == 5, 'Document archive population differs')
    for item in archive['files']:
        require(identity(ROOT / item['archive_path'])['sha256'] == item['sha256'], 'Archived document differs')
    index = read(reference(report['preservation']['git_index']))
    require(reference(index).stat().st_mtime_ns == index['mtime_ns'], 'Git index mtime changed')
    staged = subprocess.run(['git', '--no-optional-locks', 'ls-files', '--stage'], cwd=ROOT, capture_output=True, check=True).stdout
    require(staged == reference(report['preservation']['git_staging']).read_bytes(), 'Git staging changed')
    return {'files': len(old['files']), 'archived_documents': 5, 'git_index_sha256': index['sha256']}


def source_checks(report, analysis, executable):
    source = read(reference(report['source_preparation']))
    require(source['source_image'] == report['source_image'], 'Source image identities differ')
    inventory = read(reference(source['inventory']))
    file = next(f for f in inventory['files'] if f['compiled_index'] == 57)
    require(file == source['file'] == report['source_file'] and file['iso_path'] == '/DATA/BASE/FIRST.GRC;1', 'FIRST source selection differs')
    iso = ROOT / source['source_image_path']
    with open_disc(iso) as disc:
        location = extent(disc, file['iso_path'], report['source_image']['size_bytes'])
    require(all(location[k] == file[k] for k in ('iso_path', 'lba', 'offset_bytes', 'size_bytes')), 'Live FIRST extent differs')
    with iso.open('rb') as stream:
        stream.seek(file['offset_bytes'])
        stored = stream.read(file['size_bytes'])
    require(hashlib.sha256(stored).hexdigest() == file['sha256'] == '0ce7722b818ca262a98e975ea3c03256d4b182d358b5f3561e57c1f1eaeb201a', 'Original FIRST bytes differ')
    require(reference(source['artifacts']['stored']).read_bytes() == stored, 'Stored source copy differs')
    output = decompress(stored, limit=0x200000)
    decoded = output.data
    require(len(decoded) == 1005432 and output.consumed == len(stored) == 434454, 'FIRST decoder boundary differs')
    require(reference(source['artifacts']['decoded']).read_bytes() == decoded, 'Full decoded source differs')
    require(reference(source['elf']).read_bytes() == executable.data and source['decoded_size_bytes'] == len(decoded), 'Preparation ELF/output identity differs')
    helper = module('first_independent_decoder', reference(source['decoder_machine']))
    code = analysis.source_bytes(executable, helper.START, helper.END - helper.START)
    machine, audit = helper.run(executable, stored, destination=analysis.FIRST_BASE, limit=0x200000,
                                code_sha256=hashlib.sha256(code).hexdigest())
    require(machine == decoded and audit == source['decoder_machine_audit'], 'Independent fixed decoder differs')
    require(reference(source['artifacts']['machine_output']).read_bytes() == machine, 'Frozen machine output differs')
    first, second = struct.unpack_from('<II', decoded)
    require((first, second) == (0x100, 0xD200), 'FIRST header offsets differ')
    require(source['header_u32'] == list(struct.unpack('<64I', decoded[:256]))
            and source['source_span'] == {'first_header_offset': first, 'second_header_offset': second,
                'start_va': analysis.FIRST_BASE + first, 'end_va_exclusive': analysis.FIRST_BASE + second,
                'size_bytes': second - first, 'blocks_of_32_bytes': (second - first) // 32}, 'Header metadata differs')
    require(reference(source['artifacts']['palette_span']).read_bytes() == decoded[first:second], 'Header-bounded source span differs')
    require(reference(source['old_exploratory_output']).read_bytes() == decoded, 'Historical exploratory output differs')
    row = analysis.source_bytes(executable, file['compiled_entry_va'], 32)
    words = struct.unpack('<8I', row)
    require(reference(source['artifacts']['compiled_row']).read_bytes() == row, 'Compiled row differs')
    require(words[0] == file['filename_pointer_va'] and words[2] == file['lba'] == 631823
            and words[6] == 213 and words[4] == words[2] + words[6] - 1, 'Sector read metadata differs')
    require(source['read_stage'] == {'compiled_row_va': file['compiled_entry_va'], 'lba_offset': 8,
                'sector_count_offset': 24, 'sectors': words[6], 'sector_size': 2048,
                'read_start_va': analysis.FIRST_BASE + 0x91FC00 - (words[6] + 1) * 2048,
                'read_size_bytes': words[6] * 2048, 'file_size_bytes': len(stored),
                'last_sector_padding_bytes': words[6] * 2048 - len(stored)}, 'Staging metadata differs')
    argument = analysis.source_bytes(executable, 0x4B4220, 16).split(b'\0')[0].decode('ascii')
    path_format = analysis.source_bytes(executable, 0x4B1278, 16).split(b'\0')[0].decode('ascii')
    name = analysis.source_bytes(executable, words[0], 32).split(b'\0')[0].decode('ascii')
    require(argument == source['initializer_argument'] and path_format == source['loader_format']
            and path_format % argument == name == source['compiled_filename'] and name.replace('\\', '/') == file['iso_path'], 'Filename lookup differs')
    require(report['producer_audit'] == analysis.producer_audit(executable, decoded), 'Pointer producer audit differs')
    require(report['runtime_code_guards'] == analysis.guards(executable)
            and report['runtime_data_guards'] == analysis.guards(executable, analysis.DATA_GUARDS), 'Source code/data guards differ')
    require(report['static_link']['source_slot_writer_va'] == 0x253D90, 'Pointer writer differs')
    for call, target in ((0x2C2FF0, 0x253D30), (0x253D4C, 0x21E350), (0x21E4BC, 0x11B710),
                         (0x21E4E8, 0x217470), (0x216798, 0x298820)):
        word = struct.unpack('<I', analysis.source_bytes(executable, call, 4))[0]
        require(word >> 26 == 3 and ((word & 0x3FFFFFF) << 2) == target, 'Inspected call binding differs')
    queries = report['elf_queries']
    require(report['query_counts'] == {'new': 16, 'reused': 3, 'total': 19}
            and len(queries['new']) == 16 and len(queries['reused']) == 3, 'Query population differs')
    for item in queries['new'] + queries['reused']:
        query = read(reference(item))
        require(query['source_image'] == report['source_image'] and query['source_asset'] == report['source_asset'], 'Query source identity differs')
        require(analysis.replay_query(executable, query['query']) == query['results'], 'Bounded query replay differs')
    return source, decoded, stored


def state_checks(report, analysis, executable, decoded, stored):
    observations = report['observations']
    review = read(reference(report['visual_review']))
    require(len(observations) == len(review['scenes']) == 11, 'New state population differs')
    for index, row in enumerate(observations):
        capture = read(reference(row['comparison_record']))
        require(capture == row['comparison'] and row['scene_id'] == review['scenes'][index]['scene_id'], 'Capture binding differs')
        require(row['visual_observation'] == review['scenes'][index]['observation']
                and row['visual_evidence_class'] == review['scenes'][index]['evidence_class'], 'Review binding differs')
        with zipfile.ZipFile(reference(capture['state'])) as archive:
            ee = archive.read('eeMemory.bin')
            png = archive.read('Screenshot.png') if 'Screenshot.png' in archive.namelist() else None
        require(analysis.analyze_state(executable, ee, decoded, stored) == row['derived'], 'New RAM derivation differs')
        collected = capture['analysis']
        require(all(collected['fields'][key] == value for key, value in row['derived']['fields'].items() if key in collected['fields'])
                and collected['first_output_whole_match'] == row['derived']['first_output_whole_match']
                and collected['first_memory_sha256'] == row['derived']['first_memory_sha256']
                and collected['header_u32'] == row['derived']['header_u32'], 'Collector interpretation differs')
        require(reference(capture['first_memory']).read_bytes() == ee[analysis.FIRST_BASE:analysis.FIRST_BASE + len(decoded)], 'Captured FIRST bytes differ')
        require(reference(capture['pointer_slots']).read_bytes() == ee[0xC00560:0xC005A0], 'Captured pointer slots differ')
        require(reference(capture['compiled_first_row']).read_bytes() == ee[analysis.FILE_ROW:analysis.FILE_ROW + 32], 'Captured file metadata differs')
        require(capture['ee_memory_sha256'] == hashlib.sha256(ee).hexdigest(), 'Captured EE identity differs')
        if png is None:
            require(index < 2 and capture['screenshot'] is None, 'Unexpected missing screenshot')
        else:
            require(reference(capture['screenshot']).read_bytes() == png == reference(review['scenes'][index]['screenshot']).read_bytes(), 'Saved screenshot differs')
        target = capture['background_status']['target']
        require(target['hidden'] and not target['active'] and not any(w.get('kCGWindowIsOnscreen', False) for w in target['windows']), 'Capture window was not hidden')
        if index == 0:
            require(row['derived']['ee_memory_all_zero'], 'Initial execution boundary differs')
        else:
            require(all(g['match'] for g in row['derived']['guards']), 'Runtime ELF code/data guard differs')
        if index < 2:
            require(row['derived']['first_memory_all_zero'] and row['derived']['fields']['default_source_pointer'] == 0
                    and row['derived']['fields']['secondary_source_pointer'] == 0, 'Pre-load source boundary differs')
        else:
            require(row['derived']['first_output_whole_match'] and row['derived']['palette_span_whole_match']
                    and row['derived']['fields']['default_source_pointer'] == 0xC006C0
                    and row['derived']['fields']['secondary_source_pointer'] == 0xC0D7C0
                    and row['derived']['fields']['first_buffer_end'] == analysis.FIRST_BASE + len(decoded), 'Loaded source boundary differs')
    before, after = observations[1], observations[2]
    require(report['boundary']['before_state'] == before['comparison']['state'] and report['boundary']['after_state'] == after['comparison']['state'], 'Initialization boundary references differ')
    require(report['resumable_state'] == observations[-1]['comparison']['state']
            and observations[-1]['derived']['fields']['dispatch_callback'] == 0x277260, 'Final MAIN MENU state differs')
    old = read(reference(report['historical_color_checkpoint']))
    old_validation = read(reference(report['historical_color_validation']))
    require(old_validation['state'] == 'passed' and read(reference(report['historical_color_reverification'])) == old_validation, 'Historical RGB verification differs')
    historical = report['historical_source_observations']
    require(len(historical) == len(old['observations']) == 20 and report['historical_reset_finding'] == old['reset_finding'], 'Historical evidence population differs')
    for row, old_row in zip(historical, old['observations']):
        require(row['scene_id'] == old_row['scene_id'] and row['comparison_record'] == old_row['comparison_record'], 'Historical capture binding differs')
        capture = read(reference(row['comparison_record']))
        require(row['state'] == capture['state'], 'Historical state reference differs')
        with zipfile.ZipFile(reference(row['state'])) as archive:
            derived = analysis.analyze_state(executable, archive.read('eeMemory.bin'), decoded, stored)
        require(derived == row['derived'] and derived['first_output_whole_match'] and derived['palette_span_whole_match']
                and all(g['match'] for g in derived['guards']), 'Historical full source differs')
        color = derived['selected_color']
        if color is not None:
            previous = old_row['derived']['color_evidence']['default_source']
            require(color['source_word_va'] == previous['source_word_va'] and color['source_word_u16'] == previous['source_word_u16']
                    and color['table_va'] == previous['table_entry_va'] and color['table_word_u16'] == previous['table_entry_u16'], 'Historical default lookup differs')
    require(analysis.word_bindings(observations, historical) == report['word_bindings'] and len(report['word_bindings']) == 5, 'Sampled file word bindings differ')
    require([(b['decoded_file_offset'], b['source_word_u16']) for b in report['word_bindings']]
            == [(0x7102, 0xD1A3), (0x72C2, 0xD565), (0x7482, 0xFFFF), (0x74A2, 0xFFDD), (0x7662, 0xFFDD)], 'Sampled default source values differ')


def runtime_checks(report):
    launch = read(reference(report['runtime']['launch']))
    require(launch['fresh_boot'] and launch['savestate_loads'] == 0 and launch['statefile_load'] is None
            and launch['start_paused'] and launch['memory_interventions'] == 0, 'Fresh-boot provenance differs')
    require('-statefile' not in launch['arguments'] and all(a in launch['arguments'] for a in ('-nogui', '-fastboot', '-nofullscreen')), 'Runtime arguments differ')
    require(launch['background_environment'] == {'QT_MAC_DISABLE_FOREGROUND_APPLICATION_TRANSFORM': '1', 'QT_MAC_SET_RAISE_PROCESS': '0'}, 'Activation-suppression environment differs')
    require(launch['swift_source']['sha256'] == identity(ROOT / 'tools/pcsx2_background.swift')['sha256']
            and reference(launch['swift_source']).read_bytes() == (ROOT / 'tools/pcsx2_background.swift').read_bytes(), 'Preserved hiding/input supervisor differs')
    for key in ('configuration', 'runtime_helper', 'input_helper', 'bios', 'emulator'):
        reference(launch[key])
    require(launch['bios']['sha256'] == report['observed_runtime']['bios_sha256'] == '3b377ce5f7bb8d880260851867a5452b59149aeb8bb189c5df41e3bace7b8e09', 'BIOS identity differs')
    settings = configparser.ConfigParser(interpolation=None)
    settings.read(reference(report['runtime']['configuration']))
    require(settings.getboolean('UI', 'StartPaused') and not settings.getboolean('UI', 'PauseOnFocusLoss')
            and settings.getboolean('SPU2/Output', 'OutputMuted'), 'Isolated background settings differ')
    require(settings.get('Pad1', 'Circle') == 'Keyboard/F10' and settings.get('Pad1', 'Cross') == 'Keyboard/F11'
            and settings.get('Hotkeys', 'TogglePause') == 'Keyboard/F7', 'PID-directed key bindings differ')
    events = [json.loads(line) for line in reference(report['runtime']['background_events']).read_text().splitlines()]
    stop = read(reference(report['runtime']['stop']))
    exits = [e for e in events if e['event'] == 'exit']
    require(len(exits) == 1 and exits[0] == stop['supervisor_exit_event'] and exits[0]['exit_code'] == 0
            and exits[0]['focus_violations'] == 0 and exits[0]['focus_samples'] == 12945, 'Supervisor exit evidence differs')
    require(stop['processes_after'] == {'supervisor': '', 'child': ''} and stop['state'] == 'stopped_cleanly', 'Recorded process completion differs')
    require(exits[0]['hide_failures'] == sum(e['event'] == 'hide' and not e['succeeded'] for e in events) == 9, 'Raw native hide count differs')
    route = [json.loads(line) for line in reference(report['runtime']['route']).read_text().splitlines()]
    require(route[0]['action'] == 'fresh-boot-started-paused' and route[0]['savestate_loads'] == 0 and route[-1]['action'] == 'isolated-runtime-stopped', 'Route provenance differs')
    inputs = [e['result'] for e in route if e['action'] == 'background-keyboard-input']
    require(len(inputs) == stop['input_batches'] == 51 and stop['capture_hidden_checks'] == 11, 'Input/capture population differs')
    require(all(not i['pcsx2_became_active'] and i['foreground_before']['pid'] != stop['child_pid']
                and i['foreground_after']['pid'] != stop['child_pid'] for i in inputs), 'PCSX2 activated during input')
    require(stop['all_input_sources_preserved_per_batch'] == all(i['foreground_before']['input_source'] == i['foreground_after']['input_source'] for i in inputs)
            and stop['foreground_pid_changes_during_input_batches'] == sum(i['foreground_before']['pid'] != i['foreground_after']['pid'] for i in inputs), 'Input-source/foreground observation differs')
    before = next(i for i, e in enumerate(route) if e.get('scene_id') == '01-after-startup')
    after = next(i for i, e in enumerate(route) if e.get('scene_id') == '02-boot-progress')
    boundary_inputs = [e['keys'] for e in route[before + 1:after] if e['action'] == 'background-keyboard-input']
    require(boundary_inputs == [[98], [98], [122]], 'Actual pre/post initialization progression differs')
    boot = reference(report['runtime']['boot_log']).read_text()
    require('E74F7C39' in boot and 'Metal' in boot and 'ELF Loading' in boot
            and 'Found 1 game patches' in boot and 'limit24BitDepth to [mode=2]' in boot, 'Boot identity/renderer evidence differs')
    runtime = report['observed_runtime']
    require(runtime['fresh_boot'] and runtime['savestate_loads'] == 0 and runtime['initial_host_pause']
            and runtime['supervisor_focus_samples'] == exits[0]['focus_samples'] and runtime['observed_PCSX2_activations'] == 0
            and runtime['native_hide_failures'] == 9 and runtime['capture_hidden_checks'] == 11
            and runtime['input_batches'] == 51 and runtime['screenshot_count'] == 9 and runtime['stopped_cleanly']
            and runtime['all_input_sources_preserved_per_batch'] == stop['all_input_sources_preserved_per_batch']
            and runtime['foreground_pid_changes_during_input_batches'] == stop['foreground_pid_changes_during_input_batches'], 'Runtime summary differs')


def document_semantics(report, validation, updates):
    require(set(updates) == {'README.md', 'docs/scope-status.json', 'docs/text-map.json', 'docs/whole-game-scope.md', 'docs/session-handoff-2026-11-16.md'}, 'Projection population differs')
    text, scope = json.loads(updates['docs/text-map.json']), json.loads(updates['docs/scope-status.json'])
    old_text, old_scope = read(BASE / 'baseline-documents/docs/text-map.json'), read(BASE / 'baseline-documents/docs/scope-status.json')
    require(text['population'] == old_text['population'] and text['population']['value'] is None
            and text['dialogue_scope'] == old_text['dialogue_scope'], 'Translation population or adopted dialogue changed')
    counts = text['independent_audit']['resource_counts']
    require(counts['GRC_content_unresolved'] == 52 and counts['GRC_menu_source_checkpoint'] == old_text['independent_audit']['resource_counts']['GRC_menu_source_checkpoint'], 'Unresolved source/menu populations changed')
    require(scope['work_policy'] == old_scope['work_policy'] and scope['next_action'] == report['next_action'], 'Work policy or next action changed')
    graphics = next(s for s in scope['steps'] if s['id'] == 'graphics-and-containers')
    checkpoint = graphics['default_palette_source_checkpoint']
    require(checkpoint['record'] == REPORT and checkpoint['record_sha256'] == validation['report']['sha256']
            and checkpoint['statistics'] == report['source_statistics'] and graphics['next_action'] == report['next_action'], 'Current checkpoint projection differs')
    require(graphics['active_runtime_checker'] == str(Path(__file__).relative_to(ROOT)), 'Current checker points to historical evidence')
    for name in ('README.md', 'docs/whole-game-scope.md', 'docs/session-handoff-2026-11-16.md'):
        require('FIRST.GRC' in updates[name] and '1,005,432' in updates[name] and 'S1/S2' in updates[name], 'Current prose omits the source or retained scope')
    handoff = updates['docs/session-handoff-2026-11-16.md']
    require('0x0050F020' in handoff and 'null' in handoff and '52' in handoff and 'pcsx2_runtime_background.py' in handoff, 'Current handoff lacks next scope/automation')


def verify_evidence(report, report_path):
    require(set(report) == TOP_FIELDS and report['schema_version'] == 1 and report['record_id'] == 'default-palette-source-2026-11-16', 'Unknown report schema/fields')
    require(report['state'] == 'bounded_original_default_palette_source_checkpoint_complete', 'Checkpoint state differs')
    for name, item in report['artifact_identities'].items():
        reference({'path': name, **item})
    require(reference(report['checker']) == Path(__file__).resolve(), 'Checker identity/path differs')
    preserved = preservation(report)
    analysis = module('first_source_evidence_analysis', BASE / 'analysis.py')
    executable = analysis.Executable(reference(report['cache']).read_bytes())
    require(hashlib.sha256(executable.data).hexdigest() == report['source_asset']['sha256'] == '3ad96d47556cfb32982e7fa04413d93316133f86de402c9550a41653e9daad08', 'Source ELF differs')
    source, decoded, stored = source_checks(report, analysis, executable)
    state_checks(report, analysis, executable, decoded, stored)
    runtime_checks(report)
    require(report['source_statistics'] == {
        'stored_source_bytes': 434454, 'decoded_source_bytes': 1005432, 'header_bounded_palette_span_bytes': 53504,
        'header_bounded_blocks_of_32_bytes': 1672, 'fresh_captured_states': 11, 'new_pre_initialization_states': 2,
        'new_loaded_source_states': 9, 'reused_source_states': 20, 'reused_eligible_color_states': 11,
        'distinct_sampled_default_word_slots': 5, 'runtime_code_guards_per_loaded_elf_state': 6,
        'runtime_data_guards_per_loaded_elf_state': 5, 'fixed_producer_instructions': 20,
        'fixed_decoder_instructions': source['decoder_machine_audit']['executed_instructions']}, 'Source statistics differ')
    require(report['population']['GRC_content_consumer_unresolved'] == 52 and report['population']['existing_menu_source_scope_rows_unresolved'] == 10
            and report['population']['whole_game_translation_unit_denominator'] is None and report['population']['translation_units_added'] == 0
            and report['population']['source_files_added'] == 0 and report['population']['content_classifications_added'] == 0, 'Population scope changed')
    require(report['product_effect'] == {'source_images_modified': False, 'product_builds_added': 0, 'existing_evidence_modified': False,
            'translation_adoptions_added': 0, 'OCR_runs_added': 0, 'memory_interventions': 0, 'forced_routine_calls': 0}, 'Product effect differs')
    tests = reference(report['automated_tests']['log']).read_text()
    require(re.search(r'\nRan 61 tests in .*\n\nOK\s*$', tests) is not None and report['automated_tests']['tests_passed'] == 61
            and report['automated_tests']['new_tests'] == 0, 'Existing automated test result differs')
    return {'schema_version': 1, 'state': 'passed', 'record_id': 'default-palette-source-validation-2026-11-16',
            'report': ref(report_path), 'checker': ref(Path(__file__)), 'preservation': preserved,
            'source_file': report['source_file']['iso_path'], 'stored_source_bytes': len(stored), 'decoded_source_bytes': len(decoded),
            'new_captured_states': 11, 'new_pre_initialization_states': 2, 'new_loaded_source_states': 9,
            'reused_source_states': 20, 'sampled_default_word_slots': 5, 'query_replays': 19,
            'runtime_code_guards_per_loaded_elf_state': 6, 'runtime_data_guards_per_loaded_elf_state': 5,
            'fixed_pointer_instructions': 20, 'fixed_decoder_instructions': source['decoder_machine_audit']['executed_instructions'],
            'existing_tests_passed': 61, 'runtime': report['observed_runtime'],
            'GRC_content_unresolved': 52, 'existing_menu_source_scope_rows_unresolved': 10,
            'whole_game_translation_unit_denominator': None, 'claim_limit': report['claim_limit']}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--report', type=Path, default=BASE / 'record.json')
    parser.add_argument('--preflight', action='store_true')
    parser.add_argument('--documents', action='store_true')
    args = parser.parse_args()
    path = args.report.resolve()
    require(path.is_relative_to(BASE) and (args.preflight or path == BASE / 'record.json'), 'Noncanonical report requires preflight')
    report = read(path)
    if args.documents:
        require(not args.preflight, 'Current document verification requires the canonical record')
        validation = read(BASE / 'validation.json')
        require(validation['state'] == 'passed' and validation['report'] == ref(BASE / 'record.json'), 'Canonical evidence was not validated')
        updater = module('first_document_projection', BASE / 'update-documents.py')
        updates = updater.project(report, validation)
        document_semantics(report, validation, updates)
        for name, expected in updates.items():
            require((ROOT / name).read_text() == expected, 'Final document differs: ' + name)
        result = {'schema_version': 1, 'state': 'passed', 'record_id': 'default-palette-source-current-documents-validation-2026-11-16',
                  'report': ref(BASE / 'record.json'), 'evidence_validation': ref(BASE / 'validation.json'),
                  'checker': ref(Path(__file__)), 'document_update_tool': ref(BASE / 'update-documents.py'),
                  'documents_verified': [ref(name) for name in updates], 'archived_previous_documents': ref(BASE / 'baseline-documents/manifest.json'),
                  'whole_game_translation_unit_denominator': None, 'GRC_content_unresolved': 52,
                  'existing_menu_source_scope_rows_unresolved': 10, 'claim_limit': report['claim_limit']}
        freeze(BASE / 'documents-validation.json', result)
    else:
        result = verify_evidence(report, path)
        if args.preflight:
            canonical = {**result, 'report': {**result['report'], 'path': REPORT}}
            updater = module('first_document_preflight', BASE / 'update-documents.py')
            document_semantics(report, canonical, updater.project(report, canonical))
        else:
            freeze(BASE / 'validation.json', result)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
