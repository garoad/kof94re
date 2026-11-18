#!/usr/bin/env python3
"""Fingerprint every logical disc file and reconcile the compiled file list.

File identity and file-list coverage are distinct from text classification and
normal-play reachability. No original or cached asset is modified.
"""

import argparse
from collections import Counter
import csv
import hashlib
import io
import json
from pathlib import Path
import struct
import sys

from disc import PROFILE, ROOT, digest, extent, open_disc, verify
from ee_probe import Executable

TABLE_VA = 0x00446CB0
STRIDE = 32
COUNT = 483


def inspect(source):
    before = source.stat()
    baseline = verify(source, PROFILE)
    locations = {}
    with open_disc(source) as disc:
        for parent, _, names in disc.walk(iso_path='/'):
            for name in names:
                path = parent.rstrip('/') + '/' + name
                if path in locations:
                    raise ValueError('Duplicate logical ISO filename')
                locations[path] = extent(disc, path, baseline['size_bytes'])
        stream = io.BytesIO()
        disc.get_file_from_iso_fp(stream, iso_path='/SLPS_254.48;1')
    executable_bytes = stream.getvalue()
    expected = json.loads((ROOT / 'config/dialogue-catalog.json').read_text())['executable']['sha256']
    if hashlib.sha256(executable_bytes).hexdigest() != expected:
        raise ValueError('Compiled file list is not from the adopted executable')
    executable = Executable(executable_bytes)
    loop_offset = executable.offset(0x0021E268)
    if struct.unpack_from('<I', executable_bytes, loop_offset)[0] != 0x2A6201E3:
        raise ValueError('Compiled file-list loop count changed')
    compiled = []
    for index in range(COUNT):
        entry_va = TABLE_VA + index * STRIDE
        pointer = struct.unpack_from('<I', executable_bytes, executable.offset(entry_va))[0]
        offset = executable.offset(pointer, 1)
        end = executable_bytes.index(b'\0', offset)
        name = executable_bytes[offset:end].decode('ascii').replace('\\', '/')
        compiled.append((index, entry_va, pointer, name))
    if len({r[3] for r in compiled}) != COUNT or {r[3] for r in compiled} != set(locations):
        raise ValueError('Compiled filename population differs from the logical ISO file population')
    hashes = {}
    with source.open('rb') as stream:
        for location in sorted(locations.values(), key=lambda r: r['offset_bytes']):
            key = (location['offset_bytes'], location['size_bytes'])
            if key in hashes:
                continue
            stream.seek(key[0])
            checksum, remaining = hashlib.sha256(), key[1]
            while remaining:
                block = stream.read(min(remaining, 1024 * 1024))
                if not block:
                    raise ValueError('Truncated source asset')
                checksum.update(block)
                remaining -= len(block)
            hashes[key] = checksum.hexdigest()
    files = []
    for index, entry_va, pointer, name in compiled:
        location = locations[name]
        fingerprint = hashes[(location['offset_bytes'], location['size_bytes'])]
        relative = Path(name.lstrip('/').rsplit(';', 1)[0])
        cached = ROOT / 'work/extracted' / relative
        cache_state = 'not-cached'
        if cached.exists():
            if cached.stat().st_size != location['size_bytes'] or digest(cached) != fingerprint:
                raise ValueError(f'Cached source asset differs from original: {name}')
            cache_state = 'matches-source'
        files.append({'file_id': f'kof94.disc-file.{index:03d}', 'compiled_index': index,
                      'compiled_entry_va': entry_va, 'filename_pointer_va': pointer,
                      **location, 'sha256': fingerprint, 'cache_state': cache_state})
    after = source.stat()
    if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
        raise ValueError('Source changed while its file inventory was measured')
    report = {'schema_version': 1, 'purpose': 'fixed-source-file-denominator', 'source_image': baseline,
              'executable_sha256': expected, 'tool_sha256': digest(Path(__file__)),
              'compiled_file_table': {'virtual_address': TABLE_VA, 'record_stride': STRIDE,
                                      'loop_count': COUNT, 'matches_logical_iso_files': True},
              'statistics': {'logical_files': len(files), 'physical_extents': len(hashes),
                             'cache_states': dict(Counter(r['cache_state'] for r in files)),
                             'directory_counts': dict(sorted(Counter(r['iso_path'].rsplit('/', 1)[0] or '/' for r in files).items()))},
              'files': files,
              'claim_limit': 'All shipped logical files and their source bytes are accounted for, and the executable filename inventory matches exactly. Text-block populations, file consumer reachability and opaque-container interpretation are separate unresolved claims.'}
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--iso', type=Path, required=True)
    parser.add_argument('--output-dir', type=Path, default=ROOT / 'work/scope/disc')
    args = parser.parse_args()
    try:
        report = inspect(args.iso.resolve())
        output = args.output_dir.resolve()
        output.mkdir(parents=True, exist_ok=True)
        temporary = output / 'inventory.json.tmp'
        temporary.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
        temporary.replace(output / 'inventory.json')
        fields = list(report['files'][0])
        stream = io.StringIO(newline='')
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator='\n')
        writer.writeheader()
        writer.writerows(report['files'])
        temporary = output / 'inventory.csv.tmp'
        temporary.write_bytes(stream.getvalue().encode('utf-8-sig'))
        temporary.replace(output / 'inventory.csv')
        print(json.dumps({k: v for k, v in report['statistics'].items() if k != 'directory_counts'}, ensure_ascii=False))
    except (ValueError, KeyError, OSError) as exc:
        print(f'error: {exc}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
