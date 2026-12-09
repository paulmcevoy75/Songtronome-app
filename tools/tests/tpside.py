import pathlib, tempfile, os; ROOT = pathlib.Path(__file__).resolve().parents[2]; APP = (ROOT/'web'/'Songtronome.html').as_uri(); TMP = tempfile.gettempdir()
# The Trainer screen slides aside: drag its grip right (the trainer keeps playing, the tab underneath can be used and the
# grip shows the tempo at the right edge), drag/flick it back, tap to toggle, and Close still works. Screenshots in TMP.
from playwright.sync_api import sync_playwright
W, H = 400, 860
with sync_playwright() as p:
    b = p.chromium.launch(args=['--autoplay-policy=no-user-gesture-required'])
    c = b.new_context(viewport={'width': W, 'height': H}, has_touch=True, is_mobile=True); pg = c.new_page(); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
    pg.goto(APP); pg.wait_for_timeout(1200); cdp = c.new_cdp_session(pg)
    def touch(t, x, y): cdp.send('Input.dispatchTouchEvent', {'type': t, 'touchPoints': [] if t == 'touchEnd' else [{'x': x, 'y': y}]})
    def drag(x0, y, x1, steps=12, ms=25):
        touch('touchStart', x0, y)
        for i in range(1, steps + 1): touch('touchMove', x0 + (x1 - x0) * i / steps, y); pg.wait_for_timeout(ms)
        touch('touchEnd', x1, y); pg.wait_for_timeout(400)
    pg.click('#tabGroove'); pg.wait_for_timeout(300)
    pg.evaluate("async () => { trCfg('groove').on = true; await ensureCtx(); tpShow('groove'); tpPlay(); }"); pg.wait_for_timeout(1500)
    st = lambda: pg.evaluate("""() => { const g = document.getElementById('trpGrip').getBoundingClientRect(), t = document.getElementById('trPlayer');
        return {away: !!tp.away, gx: Math.round(g.x), gw: Math.round(g.width), gy: Math.round(g.y + g.height / 2), tx: t.style.transform, inert: t.inert, vis: getComputedStyle(t).visibility,
                playing: gPlaying, bpm: document.getElementById('trpGripBpm').textContent, hit: (document.elementFromPoint(200, 400) || {}).closest ? !!document.elementFromPoint(200, 400).closest('#trPlayer') : null}; }""")
    s0 = st(); pg.screenshot(path=os.path.join(TMP, 'tpside0.png'))
    drag(s0['gx'] + 15, s0['gy'], W - 20)                      # slow drag to the right
    s1 = st(); pg.screenshot(path=os.path.join(TMP, 'tpside1.png'))
    # the Groove screen is usable: tap its tempo + button (or any control) and it responds while the trainer plays
    under = pg.evaluate("() => { const e = document.elementFromPoint(200, 300); return e ? (e.id || e.className || e.tagName) : null; }")
    drag(s1['gx'] + 20, s1['gy'], 40, steps=4, ms=15)           # a flick back to the left
    s2 = st()
    touch('touchStart', s2['gx'] + 15, s2['gy']); pg.wait_for_timeout(60); touch('touchEnd', s2['gx'] + 15, s2['gy']); pg.wait_for_timeout(400)
    s3 = st()                                                    # a tap: aside again
    drag(s3['gx'] + 20, s3['gy'], W * 0.7, steps=8, ms=40)       # a short slow drag back: stays aside (nearer the right)
    s4 = st()
    touch('touchStart', s4['gx'] + 15, s4['gy']); pg.wait_for_timeout(60); touch('touchEnd', s4['gx'] + 15, s4['gy']); pg.wait_for_timeout(400)
    s5 = st()
    pg.evaluate("() => tpClose()"); pg.wait_for_timeout(200)
    s6 = pg.evaluate("() => ({grip: document.getElementById('trpGrip').hidden, trp: document.getElementById('trPlayer').hidden, playing: gPlaying, tpon: document.body.classList.contains('tpon'), away: document.body.classList.contains('tpaway')})")
    b.close()
fails = []
if s0['away'] or s0['gx'] != 0 or not s0['hit']: fails.append(f'start {s0}')
if not (s1['away'] and s1['gx'] == W - s1['gw'] and s1['inert'] and s1['vis'] == 'hidden' and s1['playing'] and s1['bpm'] and s1['hit'] is False): fails.append(f'aside {s1}')
if s2['away'] or s2['gx'] != 0 or not s2['hit'] or not s2['playing']: fails.append(f'flick back {s2}')
if not s3['away']: fails.append(f'tap aside {s3}')
if not s4['away']: fails.append(f'short drag should stay aside {s4}')
if s5['away']: fails.append(f'tap back {s5}')
if not (s6['grip'] and s6['trp'] and not s6['playing'] and not s6['tpon'] and not s6['away']): fails.append(f'close {s6}')
print('under the trainer while aside:', under, '| tempo on grip:', s1['bpm'])
print('errors:', errs)
print('PASS' if not fails and not errs else 'FAIL: ' + ' | '.join(fails))
