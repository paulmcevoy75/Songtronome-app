import pathlib, tempfile; ROOT = pathlib.Path(__file__).resolve().parents[2]; APP = (ROOT/'web'/'Songtronome.html').as_uri(); TMP = tempfile.gettempdir()
# Simple: the "Selected beats" menu plays only those beats (in beats from the bar start, over 3 bars of 4/4), and beat 1
# starts on the accent (level 2) and can be made plain; every beat's accent is the same (level 2, brown dot).
from playwright.sync_api import sync_playwright
WANT = {'all': [0,1,2,3,4,5,6,7,8,9,10,11], 'odd': [0,2,4,6,8,10], 'even': [1,3,5,7,9,11], 'one': [0,4,8],
        'andodd': [0.5,2.5,4.5,6.5,8.5,10.5], 'andeven': [1.5,3.5,5.5,7.5,9.5,11.5], 'n3': [0,3,6,9], 'n5': [0,5,10]}
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
    pg.goto(APP); pg.wait_for_timeout(1200); pg.click('#tabSimple'); pg.wait_for_timeout(200)
    run = """async sel => { await ensureCtx(); spReset(); sp().sel = sel; spRender(); const log = [], real = spSound;
      spSound = (t, l) => log.push([t, l]); try { spBeat = 0; spBars = 0; spNext = 10; spQueue = []; const bd = spBeatDur();
      for (let i = 0; i < 12; i++) spOneBeat(); return {at: log.map(([t]) => +((t - 10) / bd).toFixed(3)), lv: log.map(([, l]) => l),
      skip: [...document.querySelectorAll('#spBar .spb')].map(c => c.classList.contains('skip'))}; } finally { spSound = real; } }"""
    fails = []
    for sel, want in WANT.items():
        r = pg.evaluate(run, sel)
        ok = r['at'] == want
        print(f"{sel:8s} plays {r['at']} levels {r['lv'][:4]} faded {r['skip']} {'PASS' if ok else 'FAIL'}")
        if not ok: fails.append(sel)
    r = pg.evaluate(run, 'all')
    if r['lv'][:4] != [2, 1, 1, 1]: fails.append('beat 1 should start on the accent')
    tap = lambda k: (pg.click(f'#spBar .spdot[data-k="{k}"][data-j="0"]'), pg.wait_for_timeout(80))
    for _ in range(3): tap(0)          # accent -> crash -> silent -> plain
    tap(1)                             # beat 2 -> accent
    look = pg.evaluate("""() => [0,1].map(k => { const d = document.querySelector(`#spBar .spdot[data-k="${k}"][data-j="0"]`); return [d.className, getComputedStyle(d).backgroundColor]; })""")
    r2 = pg.evaluate(run.replace('spReset(); ', ''), 'all')
    print('start levels', r['lv'][:4], '| beat 1 plain, beat 2 accent:', look, 'levels', r2['lv'][:4])
    if r2['lv'][:4] != [1, 2, 1, 1]: fails.append('beat 1 plain / beat 2 accent levels')
    if 'acc' in look[0][0] or 'acc' not in look[1][0]: fails.append('dot classes')
    pg.screenshot(path=TMP + '/sel.png'); b.close()
print('errors:', errs)
print('PASS' if not fails and not errs else 'FAIL: ' + ', '.join(fails))
