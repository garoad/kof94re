from pathlib import Path
import argparse
import json
import mmap
import re
import struct
import sys

import rabbitizer

ROOT = Path(__file__).resolve().parents[1]
DELTA = 0xFFF00
ELF = (ROOT / 'extracted/SLPS_254.48').read_bytes()

def disasm(start, end):
    for va in range(start, end, 4):
        w = struct.unpack_from('<I', ELF, va - DELTA)[0]
        yield f'{va:08x} {w:08x} {rabbitizer.Instruction(w, va, rabbitizer.InstrCategory.R5900).disassemble()}'

def references(target):
    raw = []
    needle = struct.pack('<I', target)
    pos = ELF.find(needle, 0x100)
    while pos >= 0:
        raw.append(pos + DELTA)
        pos = ELF.find(needle, pos + 1)
    calls, branches, pairs = [], [], []
    high = []
    for offset in range(0x100, 0x3DD280, 4):
        w = struct.unpack_from('<I', ELF, offset)[0]
        va = offset + DELTA
        op, rs, rt = w >> 26, (w >> 21) & 31, (w >> 16) & 31
        imm = w & 0xFFFF
        si = imm if imm < 0x8000 else imm - 0x10000
        if op in (2, 3) and (((va + 4) & 0xF0000000) | ((w & 0x3FFFFFF) << 2)) == target:
            calls.append({'va':va, 'kind':'j' if op == 2 else 'jal'})
        if op in (1, 4, 5, 6, 7, 20, 21, 22, 23) and va + 4 + si * 4 == target:
            branches.append(va)
        high = [(a,r,v) for a,r,v in high if va-a <= 128]
        if op == 15:
            high.append((va,rt,imm<<16))
        elif op in (8, 9, 13, 24, 25):
            for a,r,v in high:
                value = (v | imm) if op == 13 else (v + si) & 0xFFFFFFFF
                if r == rs and value == target:
                    pairs.append({'high':a,'low':va,'register':rs})
    return {'target':f'{target:08x}','u32': [f'{a:08x}' for a in raw],
            'direct': [{**x,'va':f"{x['va']:08x}"} for x in calls],
            'branches':[f'{a:08x}' for a in branches],
            'pairs': [{k:(f'{v:08x}' if k != 'register' else v) for k,v in p.items()} for p in pairs]}

def extract(pattern):
    manifest = json.loads((ROOT / 'disc-manifest.json').read_text())
    source = next(ROOT.parent.glob('*.iso'))
    with source.open('rb') as s:
        for item in manifest['iso9660']['files']:
            if not re.search(pattern, item['iso_path']):
                continue
            dest = ROOT / 'extracted' / item['iso_path'].lstrip('/').split(';')[0]
            if dest.exists() and dest.stat().st_size == item['size_bytes']:
                print('existing',item['iso_path'])
                continue
            dest.parent.mkdir(parents=True,exist_ok=True)
            s.seek(item['offset_bytes'])
            remaining = item['size_bytes']
            with dest.open('wb') as out:
                while remaining:
                    block = s.read(min(1024*1024,remaining))
                    if not block:
                        raise ValueError('Truncated source')
                    out.write(block)
                    remaining -= len(block)
            print('extracted',item['iso_path'],item['size_bytes'])

def main():
    p = argparse.ArgumentParser()
    p.add_argument('command',choices=['disasm','refs','strings','extract'])
    p.add_argument('args',nargs='*')
    p.add_argument('--out',type=Path)
    ns = p.parse_args()
    if ns.command == 'disasm':
        result = '\n'.join(disasm(*(int(x,16) for x in ns.args)))
    elif ns.command == 'refs':
        result = json.dumps([references(int(x,16)) for x in ns.args],indent=2)
    elif ns.command == 'strings':
        pattern = re.compile(ns.args[0] if ns.args else '.')
        lines = []
        for m in re.finditer(rb'[\x20-\x7e]{4,}', ELF):
            s = m.group().decode('ascii')
            if pattern.search(s):
                lines.append(f'{m.start()+DELTA:08x} {s}')
        result = '\n'.join(lines)
    elif ns.command == 'extract':
        extract(ns.args[0]); return
    if ns.out:
        ns.out.parent.mkdir(parents=True,exist_ok=True)
        ns.out.write_text(result+'\n')
        print(ns.out)
    else:
        print(result)

if __name__ == '__main__':
    main()
