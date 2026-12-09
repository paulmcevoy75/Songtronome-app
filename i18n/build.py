#!/usr/bin/env python3
"""Put the translations into web/Songtronome.html.

i18n/keys.txt     one English text per line (numbers written as {n})
i18n/<lang>.txt   lines of "<line number in keys.txt><TAB><translation>"; a missing line means "keep the English"
                  (names of songs, rhythms and instruments are left out on purpose)

Run: python3 i18n/build.py            checks every file, then rewrites the block between /*I18N-DATA*/ markers
"""
import json, re, sys, pathlib

root = pathlib.Path(__file__).resolve().parent
page = root.parent / 'web' / 'Songtronome.html'
keys = root.joinpath('keys.txt').read_text(encoding='utf-8').rstrip('\n').split('\n')
data, problems = {}, []
for f in sorted(root.glob('*.txt')):
    lang = f.stem
    if lang == 'keys':
        continue
    arr = [None] * len(keys)
    for ln, line in enumerate(f.read_text(encoding='utf-8').split('\n'), 1):
        if not line.strip():
            continue
        try:
            i, t = line.split('\t', 1)
            i = int(i) - 1
            assert 0 <= i < len(keys)
        except Exception:
            problems.append(f'{lang}:{ln}: not "<number><TAB><text>"')
            continue
        t = t.strip()
        if not t:
            continue
        if t.count('{n}') != keys[i].count('{n}'):
            problems.append(f'{lang}:{ln}: {{n}} count differs from "{keys[i]}"')
            continue
        arr[i] = t
    data[lang] = arr
    have = sum(1 for x in arr if x)
    print(f'{lang}: {have} of {len(keys)} translated')
for p in problems:
    print('PROBLEM', p)
if problems and '--force' not in sys.argv:
    sys.exit(1)
block = '/*I18N-DATA*/const I18N_KEYS = ' + json.dumps(keys, ensure_ascii=False) + '; const I18N_DATA = ' + json.dumps(data, ensure_ascii=False) + ';/*/I18N-DATA*/'
s = page.read_text(encoding='utf-8')
s2, n = re.subn(r'/\*I18N-DATA\*/.*?/\*/I18N-DATA\*/', lambda m: block, s, count=1, flags=re.S)
assert n == 1, 'marker not found'
page.write_text(s2, encoding='utf-8')
print(f'wrote {len(data)} languages into {page.name}')
