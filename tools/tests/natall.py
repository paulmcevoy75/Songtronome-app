import pathlib, tempfile; ROOT = pathlib.Path(__file__).resolve().parents[2]; APP = (ROOT/'web'/'Songtronome.html').as_uri(); TMP = tempfile.gettempdir()
# Every player's background hand-off to the Android native player (SongtronomeBeat), with a stand-in player in the page.
# For each tab: plays, goes to the background, comes back. Checks there are no errors, the player got sound, the
# stretches it got join up exactly, and the sounds just before, during and after line up with no gap or pile-up
# (no gap between neighbouring sounds is much longer than the longest gap while the page played on its own).
# Usage: natall.py [tab ...]   (play simple world groove machine rubato drone)
import sys
from playwright.sync_api import sync_playwright
TABS = sys.argv[1:] or ['play', 'simple', 'world', 'groove', 'machine', 'rubato', 'drone']

MOCK = r"""
window.SongtronomeBeat = {
  log: [], first: 0, sr: 0, back: -1, drain: false, droneOn: false, closed: 0, stops: 0,
  now(){ return performance.timeOrigin + performance.now(); },
  start(sr, firstMs){ this.sr = sr; this.first = firstMs; this.log = []; this.back = -1; return true; },
  add(json){ for (const b of JSON.parse(json)){ const u = atob(b.pcm), a = new Float32Array(u.length / 2);
    for (let i = 0; i < a.length; i++){ const v = u.charCodeAt(2*i) | (u.charCodeAt(2*i+1) << 8); a[i] = (v << 16 >> 16) / 32768; }
    this.log.push({seq: b.seq, adv: b.adv, bar: b.bar, last: b.last, pcm: a}); } },
  total(){ return this.log.reduce((s, b) => s + b.adv, 0); },
  queued(){ return Math.max(0, this.total() / this.sr - Math.max(0, (this.now() - this.first) / 1000)); },
  drone(j){ this.droneOn = !!j; },
  handBack(min, drain){ this.back = min; this.drain = drain; },
  poll(){ if (this.back < 0) return '';
    if (this.drain){ const at = this.first + this.total() / this.sr * 1000; return at >= this.back ? JSON.stringify({seq: -1, at}) : ''; }
    let f = 0; for (let i = 0; i < this.log.length; i++){ const b = this.log[i], ms = this.first + f / this.sr * 1000; if (ms >= this.back){ this.cut = i; return JSON.stringify({seq: b.seq, at: ms}); } f += b.adv; }
    return ''; },
  close(){ this.closed++; }, stop(){ this.stops++; },
  // the whole stream as heard (overlap-added), from `first`
  cut: null,
  played(){ return this.cut === null ? this.log : this.log.slice(0, this.cut); },
  mix(){ const L = this.played(), n = L.reduce((s, b) => s + b.adv, 0) + this.sr * 9, o = new Float32Array(n); let f = 0;
    for (const b of L){ for (let i = 0; i < b.pcm.length && f + i < n; i++) o[f + i] += b.pcm[i]; f += b.adv; } return o.subarray(0, L.reduce((s, b) => s + b.adv, 0)); }
};
// every sound the page itself starts, in epoch ms of when it is heard
window.heard = [];
const _st = AudioScheduledSourceNode.prototype.start;
const rec = function(when){ try { if (typeof ctx !== 'undefined' && ctx && ctx === liveCtx && natR === null) heard.push(ctxEpoch() + (when || ctx.currentTime) * 1000); } catch (e){} };
for (const P of [AudioScheduledSourceNode.prototype, AudioBufferSourceNode.prototype]){
  if (!Object.prototype.hasOwnProperty.call(P, 'start')) continue; const f = P.start;
  P.start = function(...a){ if (!(this instanceof AudioBufferSourceNode && this.loop)) rec(a[0]); return f.apply(this, a); };
}
"""

START = {'play': 'start()', 'simple': 'spStart()', 'world': 'wStart()', 'groove': 'gStart()', 'machine': 'dmStart()', 'rubato': 'rbStart()', 'drone': 'droneStart()'}
STOP = {'play': 'stop()', 'simple': 'spStop()', 'world': 'wStop()', 'groove': 'gStop()', 'machine': 'dmStop()', 'rubato': 'rbStop()', 'drone': 'droneStop()'}

def onsets(x, sr):
    # starts of sounds in the native stream: energy jumps (10 ms frames)
    import math
    h = int(sr // 200); e = []
    for i in range(0, len(x) - h, h):
        s = 0.0
        for v in x[i:i + h:4]: s += v * v
        e.append(math.sqrt(s / (h / 4)))
    out = []; top = max(e, default=0); e = [0.0] + e
    for i in range(1, len(e)):
        if e[i] > 0.03 * top and e[i] > 1.8 * e[i - 1] + 0.002 * top and (not out or i - 1 - out[-1] > 3): out.append(i - 1)
    return [i * h / sr for i in out]

fails_all = []
with sync_playwright() as p:
    b = p.chromium.launch(args=['--autoplay-policy=no-user-gesture-required'])
    for tab in TABS:
        pg = b.new_page(); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
        pg.on('console', lambda m: errs.append('console: ' + m.text[:200]) if m.type == 'error' else None)
        pg.add_init_script(MOCK)
        pg.goto(APP); pg.wait_for_timeout(1500)
        pg.evaluate(f"async () => {{ await ensureCtx(); await {START[tab]}; }}"); pg.wait_for_timeout(2500)
        pg.evaluate("() => { heard.length = 0; }"); pg.wait_for_timeout(1500)
        t_bg = pg.evaluate("() => { const t = SongtronomeBeat.now(); stBackground(true); return t; }"); pg.wait_for_timeout(7000)
        t_fg = pg.evaluate("() => { const t = SongtronomeBeat.now(); stBackground(false); return t; }"); pg.wait_for_timeout(8000)
        r = pg.evaluate("""() => { const B = SongtronomeBeat, m = B.mix(); return {first: B.first, sr: B.sr, n: B.log.length, advs: B.played().map(x => x.adv),
            mix: Array.from(m.filter((v, i) => i % 2 === 0)), heard: heard.slice(), nat: !!nat, drone: B.droneOn, closed: B.closed, playing: curPlayingTab(), droneOnFlag}; }""")
        pg.evaluate(f"() => {STOP[tab]}"); pg.close()
        sr = r['sr']; fails = []
        if errs: fails.append('errors: ' + ' | '.join(errs[:3]))
        if tab == 'drone':
            if not r['n'] and not r['drone'] and not r['closed']: fails.append('drone never handed over')
            if not r['closed']: fails.append('drone-only player not closed on return')
            if r['nat']: fails.append('still native after return')
            print(f'{tab:8s} closed={r["closed"]} ' + ('PASS' if not fails else 'FAIL: ' + '; '.join(fails)))
            fails_all += fails; continue
        if not r['n']: fails.append('nothing handed over')
        if r['nat']: fails.append('still native after return')
        if r['playing'] != tab: fails.append(f'not playing after return ({r["playing"]})')
        nat_on = [r['first'] + t * 1000 for t in onsets(r['mix'], sr / 2)]
        if r['n'] and not nat_on: fails.append('native audio is silent')
        end_ms = r['first'] + sum(r['advs']) / sr * 1000
        before = sorted(h for h in r['heard'] if h < r['first'] - 1)
        after = sorted(h for h in r['heard'] if h >= end_ms - 1)
        mid = [h for h in r['heard'] if r['first'] - 1 <= h < end_ms - 1]
        if mid: fails.append(f'{len(mid)} page sounds while the native player had it')
        ev = sorted(set([round(x) for x in before + nat_on + after]))
        gaps = [b2 - a for a, b2 in zip(ev, ev[1:])]
        own = [b2 - a for a, b2 in zip(before, before[1:]) if b2 - a > 5]
        lim = max(own) * 1.3 + 30 if own else 2000
        seam = []
        for edge in (r['first'], end_ms):
            near = [(a, b2) for a, b2 in zip(ev, ev[1:]) if a <= edge + 30 and b2 >= edge - 30]
            seam += [b2 - a for a, b2 in near]
        # a quiet stroke the detector misses is fine if the sounds either side stay on the page's own even grid
        step = min(own) if own and max(own) - min(own) < 3 else None
        big = [g for g in seam if g > lim and not (step and abs(g / step - round(g / step)) * step < 3)]
        if '-v' in sys.argv or big: print('   before', [round(x - r['first']) for x in before[-4:]], 'native', [round(x - r['first']) for x in nat_on[:3]], '...', [round(x - r['first']) for x in nat_on[-4:]], 'end', round(end_ms - r['first']), 'after', [round(x - r['first']) for x in after[:4]])
        if big: fails.append(f'gap at a hand-over {max(big):.0f} ms (page alone: up to {max(own) if own else 0:.0f} ms)')
        if not after: fails.append('page did not play on after return')
        print(f'{tab:8s} {r["n"]:3d} pieces, native onsets {len(nat_on):3d}, page before {len(before):3d} after {len(after):3d}, seams {[round(x) for x in seam]} ms (limit {lim:.0f}) '
              + ('PASS' if not fails else 'FAIL: ' + '; '.join(fails)))
        fails_all += [tab + ': ' + f for f in fails]
    b.close()
print('ALL PASS' if not fails_all else f'{len(fails_all)} problems')
