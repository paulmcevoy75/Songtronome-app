import pathlib, tempfile; ROOT = pathlib.Path(__file__).resolve().parents[2]; APP = (ROOT/'web'/'Songtronome.html').as_uri(); TMP = tempfile.gettempdir()
# Simple's background hand-off to the Android native player (SongtronomeBeat), with a stand-in player in the page.
# Checks: every beat handed over is exactly one beat long, the first one starts on the beat, the page takes over
# again on the beat the player stopped at, and nothing in between slips. Usage: natbeat.py [bpm] [trainer]
import sys, json
from playwright.sync_api import sync_playwright
BPM = int(sys.argv[1]) if len(sys.argv) > 1 else 120
TRAINER = len(sys.argv) > 2

MOCK = r"""
window.SongtronomeBeat = {
  log: [], first: 0, sr: 0, back: -1, stops: 0,
  now(){ return performance.timeOrigin + performance.now(); },
  start(sr, firstMs){ this.sr = sr; this.first = firstMs; this.log = []; this.back = -1; return true; },
  add(json){ for (const b of JSON.parse(json)){ const u = atob(b.pcm), a = new Int16Array(u.length / 2);
    for (let i = 0; i < a.length; i++) a[i] = u.charCodeAt(2*i) | (u.charCodeAt(2*i+1) << 8);
    let on = -1; for (let i = 0; i < a.length; i++) if (Math.abs(a[i]) > 300){ on = i; break; }
    this.log.push({seq: b.seq, adv: b.adv, bar: b.bar, last: b.last, len: a.length, on}); } },
  total(){ return this.log.reduce((s, b) => s + b.adv, 0); },
  queued(){ return Math.max(0, this.total() / this.sr - Math.max(0, (this.now() - this.first) / 1000)); },
  handBack(min){ this.back = min; },
  poll(){ if (this.back < 0) return ''; let f = 0;
    for (const b of this.log){ const ms = this.first + f / this.sr * 1000; if (ms >= this.back) return JSON.stringify({seq: b.seq, at: ms}); f += b.adv; }
    return ''; },
  stop(){ this.stops++; }
};
"""

with sync_playwright() as p:
    b = p.chromium.launch(args=['--autoplay-policy=no-user-gesture-required'])
    pg = b.new_page(); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
    pg.add_init_script(MOCK)
    pg.goto(APP); pg.wait_for_timeout(1500)
    pg.evaluate("""([bpm, tr]) => { state.simple = Object.assign(sp(), {bpm, n: 4, d: 4}); if (tr){ const c = trCfg('simple'); c.on = true; } spRender(); }""", [BPM, TRAINER])
    pg.evaluate("() => spStart()"); pg.wait_for_timeout(1200)
    # record every beat the page schedules on its own audio engine
    pg.evaluate("""() => { window.web = []; const o = spOneBeat; spOneBeat = function(){ if (natR === null) web.push({t: spNext, k: spBeat}); return o(); }; }""")
    pg.wait_for_timeout(600)
    pg.evaluate("() => stBackground(true)"); pg.wait_for_timeout(5000)
    pg.evaluate("() => stBackground(false)"); pg.wait_for_timeout(3000)
    r = pg.evaluate("""() => ({log: SongtronomeBeat.log, first: SongtronomeBeat.first, sr: SongtronomeBeat.sr, k: ctxEpoch(), web, nat: !!nat, tr: !!trRun})""")
    pg.evaluate("() => spStop()")
    b.close()

sr, log, k = r['sr'], r['log'], r['k']
beat = 60 / BPM
print(f'{BPM} BPM, {len(log)} beats handed over, trainer {r["tr"]}, native still on: {r["nat"]}')
fails = []
if not log: fails.append('nothing handed over')
if not TRAINER:
    bad = [x for x in log if abs(x['adv'] - beat * sr) > 1]
    if bad: fails.append(f'{len(bad)} beats not one beat long, e.g. {bad[0]}')
late = [x for x in log if not 0 <= x['on'] <= 120]   # a click's 2 ms attack crosses the threshold after ~1 ms
if late: fails.append(f'{len(late)} beats not starting on their first sample, e.g. {late[0]}')
web = r['web']
before = [w for w in web if (w['t'] * 1000 + k) < r['first'] - 1]
after = [w for w in web if (w['t'] * 1000 + k) >= r['first'] - 1]
# the handed-over beats, in page time
f, nb = 0, []
for x in log: nb.append((r['first'] + f / sr * 1000 - k) / 1000); f += x['adv']
if before and nb:
    gap = nb[0] - before[-1]['t']
    if abs(gap - (60 / (BPM if not TRAINER else BPM)) ) > 0.002 and not TRAINER: fails.append(f'hand-off gap {gap:.4f}s, expected {beat:.4f}')
    print(f'hand-off: last page beat -> first native beat {gap*1000:.1f} ms')
if after and nb:
    t = after[0]['t']; near = min(nb, key=lambda x: abs(x - t))
    print(f'hand-back: page resumes {1000*(t - near):+.2f} ms from a native beat start')
    if abs(t - near) > 0.002: fails.append('page did not resume on a native beat')
    seq_i = nb.index(near); kk = (log[seq_i]['bar'])
    if after[0]['k'] == 0 and not kk: fails.append('resumed on beat 1 but that beat was not a bar start')
    ts = [w['t'] for w in after]
    if not TRAINER:
        d = [b2 - a for a, b2 in zip(ts, ts[1:])]
        if d and max(abs(x - beat) for x in d) > 1e-6: fails.append('page beats uneven after hand-back')
else:
    fails.append('page did not take over again')
print('errors:', errs)
print('FAIL: ' + '; '.join(fails) if fails else 'PASS')
