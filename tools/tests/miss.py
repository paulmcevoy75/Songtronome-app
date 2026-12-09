import pathlib, tempfile; ROOT = pathlib.Path(__file__).resolve().parents[2]; APP = (ROOT/'web'/'Songtronome.html').as_uri(); TMP = tempfile.gettempdir()
import json,re,sys
keys=set(open(ROOT/'i18n'/'keys.txt',encoding='utf-8').read().split('\n'))
S=set()
for f in sys.argv[1:]: S|=set(json.load(open(f)))
SPLIT=re.compile(r'( · | — | – |: | \+ |\. (?=[A-Z])| (?=\((?:hold to adjust|recorded|synth|high|low)\)))')
NUM=re.compile(r'\d+(?:\.\d+)?')
miss=set()
for s in S:
    k=NUM.sub('{n}',s)
    if k in keys: continue
    for p in SPLIT.split(k):
        if not p or SPLIT.fullmatch(p): continue
        p=p.strip()
        if p and p not in keys and re.search('[A-Za-z]{2}',p): miss.add(p)
print(len(S),len(miss))
for m in sorted(miss): print(repr(m))
