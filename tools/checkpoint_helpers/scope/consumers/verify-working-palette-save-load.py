#!/usr/bin/env python3
"""Verify the fixed SAVE & LOAD path, isolated card file and fresh-boot import."""

import argparse
import configparser
import importlib.util
import io
import json
from pathlib import Path
import re
import struct
import sys
import zipfile

ROOT = next(p for p in Path(__file__).resolve().parents if (p / 'config/source-profile.json').is_file())
BASE = ROOT / 'work/scope/working-palette-save-load-2026-11-16'
REPORT = BASE / 'record.json'
sys.path.insert(0, str(BASE))
from evidence import DOCUMENTS, encode, freeze, preservation, read, ref, reference, require, sha
import analysis
import card
import save_analysis
import static
from grc import decompress
from PIL import Image

SCENES = {
    'run-save': ('01-restored-main-menu', '02-game-option', '03-red-edited', '04-save-load-before-save',
                 '05-save-first-response', '07-post-format-response', '08-ram-reset-before-load',
                 '09-load-confirmation', '10-loaded-rgb-reentry', '11-main-menu-after-load'),
    'run-boot': ('01-fresh-boot-first-observation', '02-fresh-load-accepted', '03-boot-progression-after-load',
                 '04-fresh-main-menu', '05-title-ready', '06-fresh-main-menu-ready',
                 '07-fresh-loaded-rgb', '08-fresh-main-menu-return'),
}


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    value = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(value)
    return value


def report_identity(report):
    data = encode(report)
    return {'path': str(REPORT.relative_to(ROOT)), 'size_bytes': len(data), 'sha256': sha(data)}


def source_and_static(report):
    prior = read(reference(report['prior_writers_checkpoint']))
    passed = read(reference(report['prior_writers_validation']))
    require(passed['state'] == 'passed' and passed['report'] == report['prior_writers_checkpoint'],
            'Prior passing checkpoint binding differs')
    reference(passed['checker'])
    init = read(reference(report['reused_initialization']))
    require(prior['initialization'] == report['reused_initialization'] and
            all(prior[k] == report[k] for k in ('source_image', 'source_asset', 'cache')),
            'Prior fixed-source applicability differs')
    source = read(reference(init['source_preparation']))
    executable = analysis.Executable(reference(report['cache']).read_bytes())
    require(report['cache'] == init['elf'] == source['elf'] and
            sha(executable.data) == report['source_asset']['sha256'] ==
            '3ad96d47556cfb32982e7fa04413d93316133f86de402c9550a41653e9daad08', 'Fixed ELF differs')
    require(report['source_asset']['iso_path'] == '/SLPS_254.48;1' and
            init['source_image'] == source['source_image'] == report['source_image'], 'Source revision differs')
    decoded = reference(init['decoded_source']).read_bytes()
    require(init['decoded_source'] == source['artifacts']['decoded'], 'FIRST derivative provenance differs')
    source_path = ROOT / source['source_image_path']
    manifest = read(reference(report['preservation']['manifest']))
    source_identity = next(r for r in manifest['files'] if r['path'] == str(source_path.relative_to(ROOT)))
    require(all(source_identity[k] == report['source_image'][k] for k in ('size_bytes', 'sha256')),
            'Preserved source-image identity differs')
    with source_path.open('rb') as stream:
        stream.seek(report['source_asset']['offset_bytes'])
        require(stream.read(report['source_asset']['size_bytes']) == executable.data, 'Live ISO ELF differs')
        stream.seek(source['file']['offset_bytes'])
        stored = stream.read(source['file']['size_bytes'])
    require(source['file']['iso_path'] == '/DATA/BASE/FIRST.GRC;1' and
            sha(stored) == source['file']['sha256'] and decompress(stored, limit=0x200000).data == decoded,
            'Live FIRST source/output differs')
    before = reference(init['pre_writer_working']).read_bytes()
    model, bindings = analysis.default_model(executable, decoded, before)
    require(not any(before) and reference(init['initial_model']).read_bytes() == model and
            bindings == init['bindings'] and init['runtime_guards'] == analysis.guards(executable),
            'Reused fixed initializer model differs')
    require(report['query_counts'] == {'new': 23, 'reused': 2, 'total': 25} and
            len(report['queries']['new']) == 23 and len(report['queries']['reused']) == 2, 'Query population differs')
    for item in report['queries']['new'] + report['queries']['reused']:
        query = read(reference(item))
        require(all(query[k] == report[k] for k in ('source_image', 'source_asset')) and
                query['cache'] == {'path': report['cache']['path'], 'sha256_verified': report['cache']['sha256']},
                'Query source/cache identity differs: ' + item['path'])
        require(sha((ROOT / query['tool_path']).read_bytes()) == query['tool_sha256'] and
                sha((ROOT / 'tools/ee_probe.py').read_bytes()) == query['decoder_sha256'], 'Query producer differs')
        require(analysis.replay_query(executable, query['query']) == query['results'], 'Fixed ELF query replay differs')
    link = read(reference(report['static_link']))
    require(link == static.specification(executable), 'Fixed save-layout/call projection differs')
    require(analysis.source_bytes(executable, 0x4B6380, 32).split(b'\0', 1)[0] == b'/BISLPS-25449SYS' and
            analysis.source_bytes(executable, 0x4B63A0, 32).split(b'\0', 1)[0] == b'BISLPS-25449SYS',
            'ELF card-path literals differ')
    end = 2
    for row in link['chunks']:
        require(row['file_offset'] == end, 'Save-field ranges overlap or leave an unexplained gap')
        end += row['size_bytes']
    require(end == link['zero_tail_offset'] and end + link['zero_tail_size_bytes'] == static.SIZE,
            'Save-buffer extent/tail differs')
    require(not link['additional_export_caller']['runtime_execution_claimed'] and
            not report['findings']['additional_export_caller_execution_claimed'], 'Additional export execution promoted')
    return prior, executable, decoded, model


def state_checks(report, executable, decoded, model):
    observations = read(reference(report['observations']))
    rows = observations['observations']
    expected = [(run, scene) for run, scenes in SCENES.items() for scene in scenes]
    require([(r['run_id'], r['scene_id']) for r in rows] == expected, 'Captured route population/order differs')
    review = read(reference(report['visual_review']))
    require(review['state'] == 'agent-visual-observations-recorded' and len(review['scenes']) == len(rows),
            'Visual review population differs')
    require(review['gallery'] == report['gallery'] and review['contact_sheet'] == report['contact_sheet'],
            'Visual gallery/contact-sheet binding differs')
    reference(review['producer'])
    reference(report['gallery'])
    reference(report['contact_sheet'])
    saved = reference(report['parsed_game_file']).read_bytes()
    edited = bytearray(model)
    struct.pack_into('<H', edited, 2, 0x55A3)
    require(len(saved) == static.SIZE and saved[static.PALETTE_OFFSET:static.PALETTE_OFFSET + analysis.SIZE] == edited,
            'Saved whole palette differs from the normal one-word edit')
    captures = {}
    eligible, export_matches = 0, 0
    for row, visual in zip(rows, review['scenes']):
        capture = read(reference(row['comparison_record']))
        key = (row['run_id'], row['scene_id'])
        require(key == (capture['run_id'], capture['scene_id']) == (visual['run_id'], visual['scene_id']),
                'Capture/review route binding differs')
        require(row['state'] == capture['state'] and row['screenshot'] == capture['screenshot'] == visual['screenshot'] and
                row['card_snapshot'] == capture['card'] and row['working_palette'] == capture['working_palette'] and
                row['save_data'] == capture['save_data'] and row['card_sha256'] == capture['card']['sha256'],
                'Capture artifact projection differs')
        reference(capture['collector'])
        with zipfile.ZipFile(reference(capture['state'])) as archive:
            ee, png = archive.read('eeMemory.bin'), archive.read('Screenshot.png')
        require(png == reference(capture['screenshot']).read_bytes(), 'ZIP/screenshot bytes differ')
        with Image.open(io.BytesIO(png)) as picture:
            require(list(picture.size) == visual['dimensions'] == [640, 480], 'Native screenshot dimensions differ')
        derived = save_analysis.analyze_state(executable, ee, decoded, model)
        require(derived == capture['analysis'] and sha(ee) == capture['ee_memory_sha256'], 'Paused RAM derivation differs')
        require(len(derived['guards']) == 15 and len(derived['save_route_guards']) == 13 and
                all(g['match'] for g in derived['guards'] + derived['save_route_guards']), 'One of 28 source guards differs')
        require(reference(capture['first_memory']).read_bytes() == ee[analysis.FIRST:analysis.FIRST + analysis.FIRST_SIZE] == decoded and
                reference(capture['pointer_slots']).read_bytes() == ee[0xC00560:0xC005A0] and
                reference(capture['compiled_first_row']).read_bytes() == ee[0x4473D0:0x4473F0], 'Collected source metadata differs')
        initial = key in {('run-save', '01-restored-main-menu'), ('run-save', '02-game-option'),
                          ('run-save', '08-ram-reset-before-load'), ('run-boot', '01-fresh-boot-first-observation')}
        working = ee[analysis.WORKING:analysis.WORKING + analysis.SIZE]
        require(reference(capture['working_palette']).read_bytes() == working == (model if initial else edited),
                'Whole working array differs at ' + str(key))
        pointer = derived['save_buffer']['pointer_va']
        buffer = ee[pointer:pointer + static.SIZE]
        require(pointer == 0xA3F440 and reference(capture['save_data']).read_bytes() == buffer, 'Whole save-buffer capture differs')
        zero = key in {('run-save', scene) for scene in SCENES['run-save'][:4]} or key == ('run-boot', SCENES['run-boot'][0])
        require(buffer == (bytes(static.SIZE) if zero else saved), 'Export/read buffer boundary differs at ' + str(key))
        chunks = static.compare_chunks(ee, buffer)
        require(chunks == row['chunk_comparison'] and row['working_default_match'] == derived['whole_default_model_match'] and
                row['working_sha256'] == derived['working_palette_sha256'] and row['fields'] == derived['fields'] and
                row['save_route_fields'] == derived['save_route_fields'] and row['save_buffer'] == derived['save_buffer'],
                'Observation projection differs')
        should_match = not zero and key != ('run-save', '08-ram-reset-before-load')
        require(chunks['whole_export_model_match'] == should_match, 'Whole export-model result differs')
        export_matches += should_match
        if key == ('run-save', '08-ram-reset-before-load'):
            require(chunks['matching_chunks'] == 7 and chunks['chunks'][4]['different_bytes'] == 1,
                    'RAM-only reset changed another saved field')
        if not zero:
            require(struct.unpack_from('<H', buffer)[0] == 0x80 and not any(buffer[0x16DD6:]), 'Saved header/zero tail differs')
        target = capture['background_status']['target']
        require(target['hidden'] and not target['active'] and
                not any(w.get('kCGWindowIsOnscreen', False) for w in target['windows']), 'Capture was not hidden/inactive')
        launch = read(BASE / row['run_id'] / 'launch.json')
        require(target['pid'] == read(BASE / row['run_id'] / 'stop.json')['child_pid'], 'Capture target PID differs')
        require(capture['launch_history'] == {k: launch[k] for k in ('fresh_boot', 'savestate_loads', 'statefile_load')} and
                capture['evidence_class'] == 'original-iso-normal-save-load-input-with-isolated-card', 'Capture origin differs')
        ui = derived['menu_palette']
        require(row['eligible_menu_palette'] == (ui is not None), 'Menu eligibility projection differs')
        if ui is not None:
            eligible += 1
            require(ui['cell_count'] == ui['matching_cells'] == 63 and ui['selected_swatch_match'] and
                    derived['fields']['packed_word_RGB'] == [derived['fields'][c] for c in ('R', 'G', 'B')],
                    'Menu palette cells/current RGB swatch differ')
            require([derived['fields'][c] for c in ('R', 'G', 'B')] == ([20, 13, 3] if initial else [21, 13, 3]),
                    'Visible menu RGB boundary differs')
        captures[key] = capture
    require(eligible == 4 and export_matches == 12, 'Menu/export-model sample population differs')
    final = captures[('run-boot', SCENES['run-boot'][-1])]
    require(report['resumable_state'] == final['state'] and final['analysis']['fields']['dispatch_callback'] == 0x277260 and
            final['analysis']['fields']['choice'] == 4, 'Final GAME OPTION-selected MAIN MENU differs')
    findings = report['findings']
    bindings = {'before_export': ('run-save', '04-save-load-before-save'),
                'export_and_whole_model': ('run-save', '05-save-first-response'),
                'saved_card': ('run-save', '07-post-format-response'),
                'before_menu_load': ('run-save', '08-ram-reset-before-load'),
                'after_menu_load': ('run-save', '09-load-confirmation'),
                'menu_load_rgb_consumer': ('run-save', '10-loaded-rgb-reentry'),
                'before_fresh_load': ('run-boot', '01-fresh-boot-first-observation'),
                'after_fresh_load': ('run-boot', '02-fresh-load-accepted'),
                'fresh_load_rgb_consumer': ('run-boot', '07-fresh-loaded-rgb')}
    for name, key in bindings.items():
        require(findings[name] == ref(BASE / 'states' / key[0] / key[1] / 'comparison.json'), 'Finding boundary reference differs')
    require(findings['saved_palette_sha256'] == sha(edited) and findings['saved_RGB'] == [21, 13, 3] and
            findings['edited_word_offset_bytes'] == 2 and findings['edited_byte_offset'] == 3 and
            findings['before_u16_hex'] == 'd1a3' and findings['saved_u16_hex'] == '55a3', 'Saved edit finding differs')
    failure = read(reference(observations['failed_captures'][0]))
    require(len(observations['failed_captures']) == 1 and not failure['ee_state_obtained'] and
            not failure['screenshot_obtained'] and failure['outcome'] == 'no-completed-save-state', 'Failed capture promoted')
    for name in ('collector', 'card_snapshot', 'static_emulator_rule'):
        reference(failure[name])
    failed_dir = BASE / 'states/run-save/06-format-confirmed'
    require(not (failed_dir / 'state.p2s').exists() and not (failed_dir / 'Screenshot.png').exists(), 'Failed capture gained state/image')
    require(len(observations['planned_scene_mismatches']) == 2 and
            observations['planned_scene_mismatches'][0]['scene_id'] == '09-load-confirmation' and
            observations['planned_scene_mismatches'][1]['scene_id'] == '04-fresh-main-menu', 'Scene mismatches lost')
    return captures, eligible, export_matches


def card_checks(report, captures):
    index = read(reference(report['card_analysis']))
    saved = reference(index['parsed_game_file']).read_bytes()
    require(index['parsed_game_file'] == report['parsed_game_file'] and index['reader'] == ref(BASE / 'card.py'), 'Card reader/payload binding differs')
    for item in index['source_references']:
        reference(item)
    cpp = read(BASE / 'reference/source.json')
    reference({k: cpp['source_path'] if k == 'path' else cpp[k] for k in ('path', 'size_bytes', 'sha256')})
    for item in read(BASE / 'reference/format-sources.json')['sources']:
        reference({k: item[k] for k in ('path', 'size_bytes', 'sha256')})
    source = (ROOT / cpp['source_path']).read_text()
    require('m_chkaddr = 0x210;' in source and 'void FileMemoryCard::Close()' in source and
            'std::fwrite(&m_chksum[slot], sizeof(m_chksum[slot]), 1, m_file[slot])' in source,
            'Emulator-private close checksum reference differs')
    raw_index = index['cards_by_raw_sha256']
    require(len(raw_index) == 4, 'Unique card-image population differs')
    for digest, entry in raw_index.items():
        raw = reference(entry['canonical_snapshot']).read_bytes()
        parsed = card.inspect(raw)
        require(parsed == entry['analysis'] and sha(raw) == digest and len(raw) == card.RAW_SIZE and
                entry['emulator_private_checksum_raw_offset'] == 0x210 and
                entry['emulator_private_checksum_hex'] == raw[0x210:0x218].hex(), 'Card parse/raw identity differs')
        if parsed.get('target_present'):
            reader = card.Card(raw)
            payload, metadata = reader.extract()
            require(payload == saved and metadata == entry['target_file'] == parsed['target'], 'Whole FAT/directory extraction differs')
            require(metadata['path'] == card.TARGET and len(metadata['file_chain']) == 104 and
                    len(metadata['page_bindings']) == 208, 'Game-file cluster/page extent differs')
            page_data = b''.join(raw[p['card_raw_offset']:p['card_raw_offset'] + p['size_bytes']] for p in metadata['page_bindings'])
            require(page_data == saved and metadata['complete_payload_contiguous_unique'] and
                    reader.logical.find(saved) == metadata['complete_payload_contiguous_logical_offset'],
                    'Direct raw-page/whole-payload comparison differs')
    for key, capture in captures.items():
        raw = reference(capture['card']).read_bytes()
        require(sha(raw) in raw_index, 'Uncatalogued capture card')
        expected_saved = key[0] == 'run-boot' or key[1] in SCENES['run-save'][5:]
        require(bool(raw_index[sha(raw)]['analysis'].get('target_present')) == expected_saved,
                'Game file presence differs across save boundary')
    for run in SCENES:
        prepared = read(BASE / run / 'card-preparation.json')
        before = reference(prepared['initial_snapshot']).read_bytes()
        require(all(prepared['card_at_launch'][k] == prepared['initial_snapshot'][k] for k in ('size_bytes', 'sha256')) and
                prepared['slot'] == 1 and not prepared['user_and_prior_cards_modified'], 'Isolated card preparation differs')
        reference(prepared['launcher'])
        if run == 'run-save':
            require(prepared['origin']['kind'] == 'new-erased-8mb-card' and before == bytes([255]) * card.RAW_SIZE,
                    'New erased card origin differs')
            reference(prepared['origin']['reference'])
        else:
            require(prepared['origin']['kind'] == 'copy-of-observed-card-snapshot' and
                    prepared['origin']['source'] == ref(BASE / 'run-save/after-stop-card.ps2') and
                    before == reference(prepared['origin']['source']).read_bytes(), 'Fresh-boot persisted card origin differs')
        closed = read(BASE / run / 'card-after-stop.json')
        require(closed['stop_record'] == ref(BASE / run / 'stop.json') and
                closed['snapshot'] == ref(BASE / run / 'after-stop-card.ps2'), 'After-exit card binding differs')
        after = reference(closed['snapshot']).read_bytes()
        require(after == reference(closed['runtime_card_after_exit']).read_bytes(), 'After-exit snapshot/runtime card differs')
        last = reference(closed['last_paused_card']).read_bytes()
        differences = [{'raw_offset': i, 'before_u8': a, 'after_u8': b} for i, (a, b) in enumerate(zip(last, after)) if a != b]
        require(differences == closed['raw_differences'] and len(differences) == closed['different_raw_bytes_after_exit'],
                'Raw-card exit differences differ')
        require([r['raw_offset'] for r in differences] == (list(range(0x210, 0x218)) if run == 'run-save' else []),
                'Exit changed bytes outside the observed checksum field')
        payload, _ = card.Card(after).extract()
        require(payload == saved and closed['complete_payload_matches_saved_buffer'] and
                closed['target_file_sha256'] == sha(saved) and closed['target_file_size_bytes'] == len(saved) and
                closed['saved_palette_sha256'] == report['findings']['saved_palette_sha256'], 'After-exit game file differs')
    require(report['resumable_card'] == ref(BASE / 'run-boot/after-stop-card.ps2'), 'Resumable card differs')
    return len(raw_index)


def runtime_checks(report, captures):
    facts = read(reference(report['runtime_facts']))['runs']
    require(facts == report['runtime'] and [r['run_id'] for r in facts] == list(SCENES), 'Runtime run population differs')
    total = {'supervisor_focus_samples': 0, 'observed_PCSX2_activations': 0, 'native_hide_failures': 0,
             'input_batches': 0, 'foreground_pid_changes_during_input_batches': 0, 'capture_hidden_checks': 0,
             'fresh_boots': 0, 'savestate_loads': 0}
    input_sources_preserved, input_source_changes = [], 0
    for runtime in facts:
        run = runtime['run_id']
        launch = read(reference(runtime['launch']))
        stop = read(reference(runtime['stop']))
        prepared = read(reference(runtime['card_preparation']))
        require(launch['configuration'] == runtime['configuration'] and launch['memory_interventions'] == 0 and
                runtime['fresh_boot'] == launch['fresh_boot'] == (run == 'run-boot') and
                runtime['savestate_loads'] == launch['savestate_loads'] == (run == 'run-save'), 'Runtime origin differs')
        require(all(launch['artifact'][k] == report['source_image'][k] for k in report['source_image']), 'Runtime ISO identity differs')
        require(launch['statefile_load'] == (read(reference(report['prior_writers_checkpoint']))['resumable_state'] if run == 'run-save' else None) and
                ('-statefile' in launch['arguments']) == (run == 'run-save'), 'Save-state launch arguments/history differ')
        reference(launch['bios'])
        emulator = launch['emulator']
        with Path(emulator['path']).open('rb') as stream:
            require(len(data := stream.read()) == emulator['size_bytes'] and sha(data) == emulator['sha256'] and
                    emulator['version'] == '2.8.2', 'Observed emulator binary/version differs')
        require(launch['bios']['sha256'] == report['observed_runtime']['bios_sha256'] ==
                '3b377ce5f7bb8d880260851867a5452b59149aeb8bb189c5df41e3bace7b8e09', 'Runtime BIOS differs')
        for key, file in (('swift_source', 'tools/pcsx2_background.swift'), ('runtime_helper', 'tools/pcsx2_runtime_background.py')):
            require(reference(launch[key]).read_bytes() == (ROOT / file).read_bytes(), 'Preserved background helper differs')
        reference(launch['input_helper'])
        settings = configparser.ConfigParser(interpolation=None)
        settings.read(reference(runtime['configuration']))
        require(not settings.getboolean('UI', 'StartPaused') and not settings.getboolean('UI', 'StartFullscreen') and
                not settings.getboolean('UI', 'PauseOnFocusLoss') and settings.getboolean('SPU2/Output', 'OutputMuted') and
                settings.getboolean('MemoryCards', 'Slot1_Enable') and not settings.getboolean('MemoryCards', 'Slot2_Enable') and
                settings['MemoryCards']['Slot1_Filename'] == 'palette-save-load.ps2', 'Isolated launch settings differ')
        require(Path(settings['Folders']['MemoryCards']) == (BASE / run / 'runtime-data/PCSX2/memcards') and
                all(prepared['settings'][k] == runtime['configuration'][k] for k in ('size_bytes', 'sha256')),
                'Historical settings/card directory binding differs')
        for name, key in (('Circle', 'F10'), ('Cross', 'F11'), ('Square', 'F12'), ('Triangle', 'F13')):
            require(settings['Pad1'][name] == 'Keyboard/' + key, 'PID keyboard binding differs')
        config_check = read(BASE / run / 'configuration-check.json')
        require(config_check['configuration_check'] == config_check['background_settings_check'] == 'passed', 'Launch configuration check failed')
        require(launch['background_environment'] == {'QT_MAC_DISABLE_FOREGROUND_APPLICATION_TRANSFORM': '1', 'QT_MAC_SET_RAISE_PROCESS': '0'},
                'Background launch environment differs')
        events = [json.loads(line) for line in reference(runtime['background_events']).read_text().splitlines()]
        require(events[0]['event'] == 'launch' and events[0]['pid'] == stop['child_pid'] and
                events[0]['supervisor_pid'] == launch['supervisor_pid'] == stop['supervisor_pid'] and
                all(e['event'] in {'launch', 'hide', 'foreground-change', 'exit'} for e in events), 'Background event schema/identity differs')
        exits = [e for e in events if e['event'] == 'exit']
        require(len(exits) == 1 and events[-1] == exits[0] == stop['supervisor_exit_event'] and exits[0]['exit_code'] == 0 and
                exits[0]['focus_violations'] == 0 and exits[0]['pid'] == stop['child_pid'], 'Supervisor exit/focus evidence differs')
        require(exits[0]['hide_failures'] == sum(e['event'] == 'hide' and not e['succeeded'] for e in events) and
                exits[0]['focus_samples'] > 0, 'Native hide/supervisor counter differs')
        # The supervisor counts observations internally; this event log is not a per-observation trace.
        require(all(e.get('foreground', {}).get('pid') != stop['child_pid'] for e in events), 'Logged foreground became PCSX2')
        route = [json.loads(line) for line in reference(runtime['route']).read_text().splitlines()]
        require(route[0]['action'] == ('original-saved-main-menu-loaded' if run == 'run-save' else 'fresh-original-iso-boot') and
                route[0]['statefile_load'] == launch['statefile_load'] and route[0]['savestate_loads'] == launch['savestate_loads'] and
                route[0]['memory_interventions'] == route[0]['forced_routine_calls'] == 0 and
                route[0]['card_preparation'] == runtime['card_preparation'], 'Normal-input route origin differs')
        inputs = [e['result'] for e in route if e['action'] == 'background-keyboard-input']
        capture_events = [e for e in route if e['action'] == 'capture-paused-state']
        require(len(inputs) == stop['input_batches'] == runtime['input_batches'] and
                [e['scene_id'] for e in capture_events] == list(SCENES[run]) and
                len(capture_events) == stop['capture_hidden_checks'], 'Input/capture event population differs')
        for event in capture_events:
            capture = captures[(run, event['scene_id'])]
            require(event['record'] == str((BASE / 'states' / run / event['scene_id'] / 'comparison.json').relative_to(ROOT)) and
                    event['state_sha256'] == capture['state']['sha256'], 'Route capture reference differs')
        require(all(e['pid'] == stop['child_pid'] and not e['pcsx2_became_active'] and
                    e['foreground_before']['pid'] != stop['child_pid'] and e['foreground_after']['pid'] != stop['child_pid'] for e in inputs),
                'Input targeted another PID or activated PCSX2')
        preserved = all(e['foreground_before']['input_source'] == e['foreground_after']['input_source'] for e in inputs)
        input_sources_preserved.append(preserved)
        input_source_changes += sum(e['foreground_before']['input_source'] != e['foreground_after']['input_source'] for e in inputs)
        changes = sum(e['foreground_before']['pid'] != e['foreground_after']['pid'] for e in inputs)
        require(preserved == stop['all_input_sources_preserved_per_batch'] == runtime['input_sources_preserved'] and
                changes == stop['foreground_pid_changes_during_input_batches'] == runtime['foreground_pid_changes_during_input_batches'],
                'Input-source/foreground observations differ')
        segments = {}
        previous, keys = None, []
        for event in route:
            if event['action'] == 'background-keyboard-input':
                require(event['keys'] == event['result']['keycodes'], 'Recorded input keys differ')
                keys.extend(event['keys'])
            elif event['action'] == 'capture-paused-state':
                segments[(previous, event['scene_id'])] = keys
                previous, keys = event['scene_id'], []
        if run == 'run-save':
            require(109 in segments[('04-save-load-before-save', '05-save-first-response')] and
                    51 in segments[('07-post-format-response', '08-ram-reset-before-load')] and
                    109 in segments[('08-ram-reset-before-load', '09-load-confirmation')], 'SAVE/reset/LOAD normal inputs absent')
            require(sum(e['action'] == 'failed-capture-preserved' for e in route) == 1 and
                    sum(e['action'] == 'host-pause-model-reconciled-from-log' for e in route) == 1,
                    'Failed capture/pause reconciliation history lost')
        else:
            require(109 in segments[('01-fresh-boot-first-observation', '02-fresh-load-accepted')], 'Fresh-boot normal load acceptance absent')
        require(route[-1]['action'] == 'isolated-runtime-stopped' and route[-1]['child_pid'] == stop['child_pid'] and
                stop['state'] == 'stopped_cleanly' and stop['processes_after'] == {'supervisor': '', 'child': ''}, 'Clean termination history differs')
        boot = reference(runtime['boot_log']).read_text()
        require(all(value in boot for value in ('PCSX2 v2.8.2', 'E74F7C39', 'Metal', 'Found 1 game patches', 'limit24BitDepth to [mode=2]')),
                'Observed runtime game/profile differs')
        reference(runtime['card_after_stop'])
        reference(runtime['after_stop_card'])
        require(runtime['focus_samples'] == exits[0]['focus_samples'] and runtime['focus_violations'] == exits[0]['focus_violations'] and
                runtime['native_hide_failures'] == exits[0]['hide_failures'], 'Runtime fact counters differ')
        for field, value in {'supervisor_focus_samples': exits[0]['focus_samples'], 'observed_PCSX2_activations': exits[0]['focus_violations'],
                             'native_hide_failures': exits[0]['hide_failures'], 'input_batches': len(inputs),
                             'foreground_pid_changes_during_input_batches': changes, 'capture_hidden_checks': len(capture_events),
                             'fresh_boots': int(launch['fresh_boot']), 'savestate_loads': launch['savestate_loads']}.items():
            total[field] += value
    observed = report['observed_runtime']
    require(all(observed[k] == v for k, v in total.items()) and observed['stopped_cleanly'] and
            observed['all_input_sources_preserved_per_batch'] == all(input_sources_preserved) and
            observed['memory_interventions'] == observed['forced_routine_calls'] == 0,
            'Combined runtime projection differs')
    return {**total, 'all_input_sources_preserved_per_batch': all(input_sources_preserved),
            'input_source_changes_during_input_batches': input_source_changes}


def document_semantics(report, validation, updates):
    require(set(updates) == set(DOCUMENTS), 'Current document population differs')
    scope, text = [json.loads(updates[n]) for n in ('docs/scope-status.json', 'docs/text-map.json')]
    old_scope = read(BASE / 'baseline-documents/docs/scope-status.json')
    old_text = read(BASE / 'baseline-documents/docs/text-map.json')
    require(scope['work_policy'] == old_scope['work_policy'] and scope['next_action'] == report['next_action'] and
            text['population'] == old_text['population'] and text['population']['value'] is None and
            text['dialogue_scope'] == old_text['dialogue_scope'], 'Adopted policy/dialogue/denominator changed')
    counts = text['independent_audit']['resource_counts']
    old_counts = old_text['independent_audit']['resource_counts']
    for k, value in old_counts.items():
        if k != 'GRC_working_palette_writers_checkpoint':
            require(counts[k] == value, 'Earlier resource population/checkpoint changed: ' + k)
    old_graphics = next(s for s in old_scope['steps'] if s['id'] == 'graphics-and-containers')
    graphics = next(s for s in scope['steps'] if s['id'] == 'graphics-and-containers')
    cp = graphics['working_palette_save_load_checkpoint']
    require(cp['record'] == str(REPORT.relative_to(ROOT)) and cp['record_sha256'] == validation['report']['sha256'] and
            cp['statistics'] == report['statistics'] and cp['findings'] == report['findings'] and
            cp['runtime_observations'] == report['observed_runtime'] and graphics['next_action'] == report['next_action'] and
            graphics['active_runtime_checker'] == str(Path(__file__).relative_to(ROOT)) and
            cp['input_source_changes_during_input_batches'] == validation['runtime_detail']['input_source_changes_during_input_batches'] == 1,
            'Current checkpoint projection differs')
    historical = graphics['working_palette_writers_checkpoint']
    require(all(historical[k] == v for k, v in old_graphics['working_palette_writers_checkpoint'].items()) and
            historical['save_load_followup_record'] == cp['record'] and
            'baseline-documents' in historical['document_validation_scope'], 'Historical writers evidence/scope changed')
    require(counts['GRC_content_unresolved'] == 52 and counts['GRC_menu_source_checkpoint'] == old_counts['GRC_menu_source_checkpoint'] and
            counts['GRC_working_palette_save_load_checkpoint']['statistics'] == report['statistics'], 'Unresolved/count projection differs')
    require(scope['validation']['automated_tests'].startswith('Reused prior 61-test passing evidence; no new test run'),
            'Prior tests presented as a new test run')
    for name in ('README.md', 'docs/whole-game-scope.md', 'docs/session-handoff-2026-11-16.md'):
        require(all(value in updates[name] for value in ('4,096', '106,496', 'SAVE & LOAD', 'Select', '새 부팅')),
                'Current prose omits save/load boundaries: ' + name)
    handoff = updates['docs/session-handoff-2026-11-16.md']
    require(all(value in handoff for value in ('FIRST.GRC', '0x0026DBB0', '0x0026DCC0', '0x15C4A', 'null', '52',
                'pcsx2_runtime_background.py', '19회', '30,107', '57294', '57315', '59157', '59185',
                report['resumable_state']['path'], report['resumable_state']['sha256'])), 'Handoff omits identities or limits')
    require('대전' in handoff and 'GS' in handoff and '완전한 헤드리스' in handoff, 'Handoff omits the next unresolved consumer/host limit')
    require('1묶음에서 ABC→한국어' in handoff and not report['observed_runtime']['all_input_sources_preserved_per_batch'],
            'Observed input-source change omitted or presented as full preservation')


def verify_evidence(report):
    require(report['schema_version'] == 1 and report['record_id'] == 'kof94.working-palette-save-load.2026-11-16' and
            report['state'] == 'bounded_working_palette_save_load_checkpoint_complete', 'Unknown checkpoint schema/state')
    require(reference(report['checker']) == Path(__file__).resolve(), 'Checker identity differs')
    require({r['path'] for r in report['tools']} == {str(p.relative_to(ROOT)) for p in BASE.glob('*.py')}, 'Checkpoint tool population differs')
    for item in report['tools']:
        reference(item)
    reference(report['document_update_tool'])
    preserved = preservation()
    require(preserved['preserved_files'] == report['preservation']['files'], 'Preserved-file denominator differs')
    for key in ('manifest', 'document_archive', 'git_index', 'git_staging'):
        reference(report['preservation'][key])
    prior, executable, decoded, model = source_and_static(report)
    captures, eligible, export_matches = state_checks(report, executable, decoded, model)
    raw_cards = card_checks(report, captures)
    total = runtime_checks(report, captures)
    stats = {'new_states': len(captures), 'new_screenshots': len(captures), 'runs': len(SCENES),
             'fresh_boots': total['fresh_boots'], 'save_state_loads': total['savestate_loads'],
             'isolated_card_formats': 1, 'game_card_saves': 1, 'game_card_loads': 2,
             'working_array_bytes': analysis.SIZE, 'game_file_bytes': static.SIZE, 'code_data_guards_per_state': 28,
             'eligible_menu_states': eligible, 'menu_cells_per_eligible_state': 63, 'menu_cell_checks': eligible * 63,
             'swatch_checks': eligible, 'unique_raw_card_images': raw_cards, 'failed_capture_attempts': 1,
             'planned_scene_mismatches': 2, 'new_tests_run': 0, 'prior_runtime_states_reanalysed': 0}
    require(stats == report['statistics'], 'Statistics differ from evidence')
    findings, link = report['findings'], read(reference(report['static_link']))
    for key, expected in {'working_palette_va': analysis.WORKING, 'working_palette_size_bytes': analysis.SIZE,
                          'save_buffer_pointer_slot_va': save_analysis.BUFFER_SLOT, 'save_buffer_va': 0xA3F440,
                          'save_file_size_bytes': static.SIZE, 'palette_file_offset': static.PALETTE_OFFSET,
                          'file_path': card.TARGET, 'export_header_u16_le': 0x80, 'zero_tail_bytes': link['zero_tail_size_bytes']}.items():
        require(findings[key] == expected, 'Save finding differs: ' + key)
    for key, path in {'after_first_process_exit': 'run-save/card-after-stop.json',
                      'fresh_boot_card_origin': 'run-boot/card-preparation.json',
                      'after_fresh_process_exit': 'run-boot/card-after-stop.json'}.items():
        require(findings[key] == ref(BASE / path), 'Persistence boundary reference differs')
    tests = report['automated_tests']
    previous = tests['previous_passing_evidence']
    require(tests['new_runs'] == 0 and previous == prior['automated_tests'] and previous['prior_tests_passed'] == 61 and
            re.search(r'\nRan 61 tests in .*\n\nOK\s*$', reference(previous['prior_log']).read_text()) is not None,
            'Previous passing test identity/scope differs')
    require(report['population'] == {'new_runtime_character_ids': [0], 'edited_working_words': [1],
            'GRC_content_consumer_unresolved': 52, 'existing_menu_source_scope_rows_unresolved': 10,
            'whole_game_translation_unit_denominator': None, 'translation_units_added': 0,
            'source_files_added': 0, 'content_classifications_added': 0}, 'Translation/source population changed')
    require(report['product_effect'] == {'product_builds': 0, 'translation_adoptions': 0, 'OCR_runs': 0,
            'memory_interventions': 0, 'forced_routine_calls': 0, 'prior_card_writes': 0}, 'Product effect changed')
    result = {'schema_version': 1, 'state': 'passed', 'record_id': 'kof94.working-palette-save-load-validation.2026-11-16',
              'report': report_identity(report), 'checker': ref(Path(__file__)), 'preservation': preserved,
              'statistics': stats, 'query_replays': report['query_counts'], 'whole_export_model_matches': export_matches,
              'runtime': report['observed_runtime'], 'runtime_detail': total, 'prior_tests_passed_reused': 61, 'new_test_runs': 0,
              'whole_game_translation_unit_denominator': None, 'GRC_content_unresolved': 52,
              'existing_menu_source_scope_rows_unresolved': 10, 'claim_limit': report['claim_limit']}
    updater = module('save_load_document_projection', reference(report['document_update_tool']))
    document_semantics(report, result, updater.project(report, result))
    return result


def verify_documents(report):
    require(ref(REPORT) == report_identity(report), 'Canonical record encoding/identity differs')
    validation = read(BASE / 'validation.json')
    require(validation['state'] == 'passed' and validation['report'] == ref(REPORT) and
            validation['checker'] == ref(Path(__file__)), 'Evidence is not validated against this checker')
    updater = module('save_load_current_documents', reference(report['document_update_tool']))
    updates = updater.project(report, validation)
    document_semantics(report, validation, updates)
    plan = read(BASE / 'document-write-plan.json')
    archive = read(reference(report['preservation']['document_archive']))
    by_path = {r['path']: r for r in archive['files']}
    require(plan['record'] == ref(REPORT) and plan['validation'] == ref(BASE / 'validation.json') and
            plan['document_update_tool'] == report['document_update_tool'] and
            plan['previous_documents'] == report['preservation']['document_archive'] and
            len(plan['writes']) == len(DOCUMENTS) and {w['path'] for w in plan['writes']} == set(DOCUMENTS), 'Write plan baseline/population differs')
    for item in plan['writes']:
        name = item['path']
        require(item['writer'] == 'validated-save-load-current-document-projection' and
                item['before'] == {k: by_path[name][k] for k in ('path', 'size_bytes', 'sha256')} and
                item['before_mtime_ns'] == by_path[name]['mtime_ns'], 'Expected document pre-image differs')
        require(ref(name) == item['after'] and reference(item['projection']).read_bytes() == (ROOT / name).read_bytes() == updates[name].encode(),
                'Final current/projected bytes differ: ' + name)
    promotion = read(BASE / 'promotion.json')
    require(promotion['state'] == 'current-documents-written-and-byte-checked' and
            promotion['write_plan'] == ref(BASE / 'document-write-plan.json') and
            promotion['documents'] == [ref(w['path']) for w in plan['writes']], 'Promotion byte check differs')
    return {'schema_version': 1, 'state': 'passed', 'record_id': 'kof94.working-palette-save-load-documents-validation.2026-11-16',
            'report': ref(REPORT), 'evidence_validation': ref(BASE / 'validation.json'), 'checker': ref(Path(__file__)),
            'document_update_tool': report['document_update_tool'], 'documents_verified': [ref(n) for n in DOCUMENTS],
            'archived_previous_documents': report['preservation']['document_archive'], 'write_plan': ref(BASE / 'document-write-plan.json'),
            'promotion': ref(BASE / 'promotion.json'), 'whole_game_translation_unit_denominator': None,
            'GRC_content_unresolved': 52, 'existing_menu_source_scope_rows_unresolved': 10,
            'claim_limit': report['claim_limit']}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--documents', action='store_true')
    args = parser.parse_args()
    report = read(REPORT)
    require(ref(REPORT) == report_identity(report), 'Canonical record encoding differs')
    result = verify_documents(report) if args.documents else verify_evidence(report)
    freeze(BASE / ('documents-validation.json' if args.documents else 'validation.json'), result)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
