"""Discovery only. Candidate search does not establish the extraction denominator."""
from pathlib import Path
from collections import defaultdict, Counter
import json
import struct

ROOT = Path(__file__).resolve().parents[2]
DATA = (ROOT / 'work/extracted/SLPS_254.48').read_bytes()
BIAS = 1048320
SPEC = json.loads((ROOT / 'config/dialogue-encoding.json').read_text())
GLYPHS = {int(k, 16) + i: c for k, row in SPEC['glyph_rows'].items() for i, c in enumerate(row)}


def glyph_id(code):
    for rule in SPEC['glyph_rules']:
        if rule['first'] <= code <= rule['last']:
            operation = rule['operation']
            if operation == 'identity':
                exception = rule.get('exception', {})
                return exception['glyph_id'] if code == exception.get('code') else code
            if operation == 'subtract':
                return code - rule['value']
            if operation == 'constant':
                return rule['value']
            if operation == 'masked-add':
                return (code & rule['mask']) + rule['value']
    raise ValueError(f'Unknown source code {code:04x}')


def parse(address):
    offset = address - BIAS
    if offset < 256 or offset >= len(DATA) or offset % 2:
        return None
    codes = []
    text = []
    for cursor in range(offset, min(offset + 2048, len(DATA) - 1), 2):
        code = struct.unpack_from('>H', DATA, cursor)[0]
        codes.append(code)
        if code == 0xFFFF:
            return {'address': address, 'size_bytes': cursor + 2 - offset,
                    'codes': codes, 'text': ''.join(text)}
        if code == 13:
            text.append('\n')
        elif code == 0:
            text.append('　')
        elif code == 0xFFFE:
            text.append('[LAYOUT_RESET]')
        else:
            try:
                glyph = glyph_id(code)
                text.append(GLYPHS[glyph])
            except (ValueError, KeyError):
                return None
    return None


references = defaultdict(list)
for offset in range(256, len(DATA) - 3, 4):
    value = struct.unpack_from('<I', DATA, offset)[0]
    if 0x400000 <= value < BIAS + len(DATA):
        references[value].append({'kind': 'u32-pointer-candidate', 'storage_address': offset + BIAS})

# LUI/ADDIU candidates: an independent constant-discovery audit, not a CFG claim.
for offset in range(256, len(DATA) - 3, 4):
    word = struct.unpack_from('<I', DATA, offset)[0]
    if word >> 26 != 15 or not 0x40 <= (word & 0xFFFF) <= 0x4D:
        continue
    register = (word >> 16) & 31
    for following in range(offset + 4, min(offset + 100, len(DATA) - 3), 4):
        low = struct.unpack_from('<I', DATA, following)[0]
        if low >> 26 == 9 and ((low >> 21) & 31) == register and ((low >> 16) & 31) == register:
            immediate = struct.unpack('<h', struct.pack('<H', low & 0xFFFF))[0]
            value = ((word & 0xFFFF) << 16) + immediate
            if 0x400000 <= value < BIAS + len(DATA):
                references[value].append({'kind': 'lui-addiu-candidate',
                                          'storage_address': offset + BIAS,
                                          'low_instruction_address': following + BIAS})
            break

candidates = {}
for address, refs in references.items():
    record = parse(address)
    if record is not None:
        record['references'] = refs
        candidates[address] = record
for address in range(0x400000, BIAS + len(DATA), 16):
    record = parse(address)
    if record is not None and address not in candidates:
        record['references'] = []
        candidates[address] = record

ranked = []
for address, record in sorted(candidates.items()):
    # Ranking only. Everything remains in the raw candidate artifact.
    t = record['text']
    japanese = sum(0x3040 <= ord(c) <= 0x9FFF for c in t)
    markers = t.count('○') + t.count('●')
    record['japanese_characters'] = japanese
    record['marker_characters'] = markers
    record['review_rank'] = ('readable-prose-candidate' if japanese >= 4 and markers < 3
                             else 'unclassified-candidate')
    ranked.append(record)
output = ROOT / 'work/probes/dialogue-all-candidates.json'
output.write_text(json.dumps(ranked, ensure_ascii=False, indent=2) + '\n')
print(json.dumps({'total_candidates': len(ranked), 'ranks': dict(Counter(r['review_rank'] for r in ranked))}))
for r in ranked:
    if r['review_rank'] == 'readable-prose-candidate':
        print(f"{r['address']:08x} {r['size_bytes']:4d} {len(r['references']):3d} {r['text'].replace(chr(10), ' / ')}")
