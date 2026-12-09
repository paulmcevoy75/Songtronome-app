import pathlib, tempfile; ROOT = pathlib.Path(__file__).resolve().parents[2]; APP = (ROOT/'web'/'Songtronome.html').as_uri(); TMP = tempfile.gettempdir()
# Trainer: reaching the target tempo plays one gong on that downbeat (not the crash marker), then the tempo stays.
# Steps and frog modes on Simple (fast: 1 bar per repeat, a high tempo), plus Groove; and the gong renders (~2 s, no clipping).
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b = p.chromium.launch(args=['--autoplay-policy=no-user-gesture-required']); pg = b.new_page(); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
    pg.goto(APP); pg.wait_for_timeout(1200)
    spy = """window.gl = []; window.ml = []; const g0 = gong, m0 = trMark; gong = t => { gl.push([t, trNowBpm(t)]); return g0(t); }; trMark = (r, c, at) => { ml.push(at); return m0(r, c, at); };"""
    pg.evaluate("() => { " + spy + " }")
    res = {}
    for name, cfg, tab, start, stop in [
        ('simple steps', "{on:true, mode:'steps', startBy:'pct', start:80, target:300, reps:1, incBy:'pct', inc:10, bars:1, atEnd:'keep', mark:'crash'}", 'simple', 'spStart()', 'spStop()'),
        ('simple frog', "{on:true, mode:'frog', startBy:'pct', start:90, target:300, frogBy:'reps', frogReps:3, bars:1, atEnd:'keep', mark:'crash'}", 'simple', 'spStart()', 'spStop()'),
        ('groove steps', "{on:true, mode:'steps', startBy:'pct', start:85, target:400, reps:1, incBy:'pct', inc:10, atEnd:'keep', mark:'crash'}", 'groove', 'gStart()', 'gStop()')]:
        pg.evaluate(f"async () => {{ gl.length = 0; ml.length = 0; if ('{tab}' === 'simple') spSetBpm(300); else gSetBpm(400); Object.assign(trCfg('{tab}'), {cfg}); await ensureCtx(); await {start}; }}")
        pg.wait_for_timeout(14000 if 'frog' in name else 9000)   # a frog climb lasts at least 10 s
        r = pg.evaluate(f"() => ({{g: gl.slice(), m: ml.length, now: trNowBpm(), target: trRun && trRun.target, playing: curPlayingTab()}})"); pg.evaluate(f"() => {stop}")
        ok = len(r['g']) == 1 and abs(r['g'][0][1] - r['target']) < 0.6 and abs(r['now'] - r['target']) < 0.01 and r['playing'] == tab
        print(f"{name:13s} gongs {len(r['g'])} at {[round(x[1],1) for x in r['g']]} BPM, tempo markers {r['m']}, now {r['now']:.1f} / target {r['target']} playing={r['playing']} {'PASS' if ok else 'FAIL'}")
        res[name] = ok
    ren = pg.evaluate("""async () => { const sr = 44100, off = new OfflineAudioContext(1, sr * 3, sr), keep = [ctx, bus, cats, master];
        try { ctx = off; bus = null; cats = null; master = off.destination; gong(0.1); } finally { [ctx, bus, cats, master] = keep; }
        const d = (await off.startRendering()).getChannelData(0); let pk = 0, last = 0; for (let i = 0; i < d.length; i++){ const a = Math.abs(d[i]); if (a > pk) pk = a; if (a > 0.001) last = i; }
        return {peak: pk, ends: last / sr}; }""")
    print('gong render: peak', round(ren['peak'], 2), 'heard until', round(ren['ends'], 2), 's')
    b.close()
ok = all(res.values()) and 0.2 < ren['peak'] < 1 and 1.2 < ren['ends'] < 2.4 and not errs
print('errors:', errs); print('PASS' if ok else 'FAIL')
