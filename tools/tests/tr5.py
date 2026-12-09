import pathlib, tempfile; ROOT = pathlib.Path(__file__).resolve().parents[2]; APP = (ROOT/'web'/'Songtronome.html').as_uri(); TMP = tempfile.gettempdir()
# Trainer: one tap on "stay at this tempo" turns it on and one turns it off; the settings sheet has Start at the top
# and a "Sound at the target" choice (gong / none); tapping a number box selects it so typing replaces it; at the target
# − and + appear and move the tempo 1 BPM (more when held).
from playwright.sync_api import sync_playwright
fails = []
with sync_playwright() as p:
    b = p.chromium.launch(args=['--autoplay-policy=no-user-gesture-required']); c = b.new_context(viewport={'width': 400, 'height': 860}, has_touch=True, is_mobile=True); pg = c.new_page(); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
    pg.goto(APP); pg.wait_for_timeout(1200); cdp = c.new_cdp_session(pg)
    def xy(sel): return pg.evaluate(f"(() => {{ const r = document.querySelector('{sel}').getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2]; }})()")
    def tap(sel, hold=60):
        x, y = xy(sel); cdp.send('Input.dispatchTouchEvent', {'type': 'touchStart', 'touchPoints': [{'x': x, 'y': y}]}); pg.wait_for_timeout(hold)
        cdp.send('Input.dispatchTouchEvent', {'type': 'touchEnd', 'touchPoints': []}); pg.wait_for_timeout(300)
    pg.click('#tabSimple'); pg.wait_for_timeout(200)
    # the settings sheet: Start at the top, gong choice, select-on-focus
    pg.evaluate("() => { const c = trCfg('simple'); Object.assign(c, {on: true, mode: 'steps', startBy: 'pct', start: 60, target: 300, reps: 1, inc: 10, incBy: 'pct', bars: 1, gong: true}); spSetBpm(300); trSheet('simple'); }")
    top = pg.evaluate("() => { const g = document.getElementById('trGo'), h = document.querySelector('.sheet .shh'); return !!g && Math.abs(g.getBoundingClientRect().y - h.getBoundingClientRect().y) < 30; }")
    if not top: fails.append('Start not at the top')
    pg.click('#trTarget'); pg.keyboard.type('250'); pg.wait_for_timeout(100)
    tv = pg.evaluate("() => [document.getElementById('trTarget').value, trCfg('simple').target]")
    if tv[0] != '250' or tv[1] != 250: fails.append(f'typing did not replace the target {tv}')
    pg.select_option('#trGong', '0'); g0 = pg.evaluate("trCfg('simple').gong"); pg.select_option('#trGong', '1')
    if g0 is not False or not pg.evaluate("trCfg('simple').gong"): fails.append('gong option')
    pg.evaluate("() => { trCfg('simple').target = 300; document.getElementById('trTarget').value = 300; }")
    pg.evaluate("() => ensureCtx()"); pg.click('#trGo'); pg.wait_for_timeout(500)
    started = pg.evaluate("[!document.querySelector('.sheetbg'), !document.getElementById('trPlayer').hidden, curPlayingTab()]")
    if started != [True, True, 'simple']: fails.append(f'Start did not start {started}')
    hid = pg.evaluate("document.getElementById('trpUp').hidden")
    # one tap each way on "stay at this tempo"
    st = lambda: pg.evaluate("[tp.held, trRun && trRun.held]")
    tap('#trpRep'); a = st(); tap('#trpRep'); bb = st()
    if a != [True, True] or bb != [False, False]: fails.append(f'hold toggle {a} {bb}')
    pg.wait_for_timeout(8000)
    at = pg.evaluate("[trAtTarget(), document.getElementById('trpUp').hidden, trNowBpm()]")
    tap('#trpUp'); up1 = pg.evaluate("trNowBpm()"); tap('#trpDown'); tap('#trpDown'); dn = pg.evaluate("trNowBpm()")
    tap('#trpUp', hold=1500); held = pg.evaluate("trNowBpm()")
    box = pg.evaluate("document.getElementById('trpBpm').textContent")
    print('before target: buttons hidden', hid, '| at target', at, '| +1 ->', up1, '| -2 ->', dn, '| held + ->', held, 'shown', box)
    if not hid: fails.append('− + shown before the target')
    if not (at[0] and not at[1] and at[2] == 300 and up1 == 301 and dn == 299 and held > 305): fails.append('nudge')
    pg.wait_for_timeout(2500)
    if pg.evaluate("trNowBpm()") != held: fails.append('nudge lost on the next repeat')
    b.close()
print('errors:', errs); print('PASS' if not fails and not errs else 'FAIL: ' + ' | '.join(fails))
