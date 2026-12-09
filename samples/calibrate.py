#!/usr/bin/env python3
"""Embed samples/wav/*.wav into web/Songtronome.html and level each one to the synthesized sound it replaces.

The app is loaded in headless Chromium with every gain at 1. For each recording the old recipe is rendered and the
gain is set so the two have the same loudness (RMS over the first moments of the hit: 100 ms for drums, longer for
cymbals and bells). The block between /*SAMPLES-BEGIN*/ and /*SAMPLES-END*/ is then rewritten with the final gains.

Usage: calibrate.py      (needs: pip install playwright; playwright install chromium)
"""
import base64, glob, json, os, re, shutil, tempfile
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HTML = os.path.join(ROOT, 'web', 'Songtronome.html')
WAV = os.path.join(ROOT, 'samples', 'wav')
BLOCK = re.compile(r'/\*SAMPLES-BEGIN\*/.*?/\*SAMPLES-END\*/', re.S)
LONG = {'tanpura': 7.0, 'kit_ride': 0.5, 'kit_ride2': 0.5, 'kit_crash': 0.5, 'tri_o': 0.3, 'ting': 0.3, 'kit_openhat': 0.3}

def block(samples, gains):
    return '/*SAMPLES-BEGIN*/const SAMPLES = ' + json.dumps(samples, separators=(',', ':')) + ', SAMPLE_GAIN = ' + json.dumps(gains, separators=(',', ':')) + ';/*SAMPLES-END*/'

KEY = {'riq_X_loud': 'riq_X'}  # see FILE in prepare.py
samples = {KEY.get(n := os.path.splitext(os.path.basename(p))[0], n): base64.b64encode(open(p, 'rb').read()).decode() for p in sorted(glob.glob(os.path.join(WAV, '*.wav')))}
src = open(HTML, encoding='utf-8').read()
assert BLOCK.search(src), 'no SAMPLES block in the HTML'
tmp = os.path.join(tempfile.mkdtemp(), 'cal.html')
open(tmp, 'w', encoding='utf-8').write(BLOCK.sub(lambda m: block(samples, {}), src))

JS = r"""
async ([names, long]) => {
  await ensureCtx(); await ensureDrums();
  const sr = ctx.sampleRate, real = ctx, realBus = bus, realCats = cats;
  const rms = (x, sec) => { const n = Math.min(x.length, Math.round(sec * sr)); let s = 0; for (let i = 0; i < n; i++) s += x[i] * x[i]; return Math.sqrt(s / Math.max(1, n)); };
  async function graph(fn, sec){
    const off = new OfflineAudioContext(1, Math.ceil(sec * sr), sr);
    ctx = off; bus = off.destination; cats = null;
    try { fn(off); } finally { ctx = real; bus = realBus; cats = realCats; }
    return (await off.startRendering()).getChannelData(0);
  }
  const kit = ['kick', 'snare', 'rim', 'hat', 'openhat', 'pedal'];
  const out = {};
  for (const name of names){
    let ref = null;
    if (name.startsWith('kit_') && kit.includes(name.slice(4))) ref = await graph(off => drumGraph(off, off.destination, name.slice(4), 0), DRUM_LEN[name.slice(4)]);
    else if (name === 'kit_ride' || name === 'kit_ride2') ref = makeRide(sr, name === 'kit_ride' ? 12345 : 777);
    else if (name === 'kit_crash') ref = await graph(() => { const keep = SAMPLES.kit_crash; delete SAMPLES.kit_crash; delete sampleBufs['kit_crash@' + sr]; try { crash(0); } finally { SAMPLES.kit_crash = keep; delete sampleBufs['kit_crash@' + sr]; delete samplePCMs['kit_crash@' + sr]; } }, 2.4);
    else if (['kit_cowbell', 'kit_clave', 'kit_bell'].includes(name)){
      const fn = {kit_cowbell: () => cowbell(0), kit_clave: () => clave(0, true), kit_bell: () => bell(0, true)}[name];
      ref = await graph(() => { const keep = SAMPLES[name]; delete SAMPLES[name]; delete sampleBufs[name + '@' + sr]; try { fn(); } finally { SAMPLES[name] = keep; delete sampleBufs[name + '@' + sr]; delete samplePCMs[name + '@' + sr]; } }, 0.6);
    }
    else if (name === 'sp_wood'){
      const s = sp(), keep = [s.sound, s.vol]; s.sound = 'wood'; s.vol = 1;
      ref = await graph(() => { const k = SAMPLES.sp_wood; delete SAMPLES.sp_wood; delete sampleBufs['sp_wood@' + sr]; try { spSound(0, 1); } finally { SAMPLES.sp_wood = k; delete sampleBufs['sp_wood@' + sr]; delete samplePCMs['sp_wood@' + sr]; } }, 0.2);
      ref = ref.map(v => v / 0.75); [s.sound, s.vol] = keep;
    }
    else if (name === 'tanpura') ref = WSYN.tanpuraSynth(sr, 131.4, 0.75, 7.8);
    else if (/^b[uej]_\d+$/.test(name)) ref = WSYN.synth('bass', sr, 440 * Math.pow(2, (+name.split('_')[1] - 69) / 12));
    else if (/^d[cvop]_\d+$/.test(name)){ out[name] = {g: 1.6, pk: 0.8}; continue; }
    else ref = WSYN.synth(name, sr, SAMPLE_F0[name] || 0);
    const rec = samplePCM(name, sr);
    if (!ref || !rec){ out[name] = null; continue; }
    const w = long[name] || 0.1, g = rms(ref, w) / Math.max(1e-9, rms(rec, w));
    let pk = 0; for (const v of rec) pk = Math.max(pk, Math.abs(v));
    out[name] = {g, pk: pk * g};
  }
  return out;
}
"""

with sync_playwright() as p:
    b = p.chromium.launch(args=['--autoplay-policy=no-user-gesture-required'])
    pg = b.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto('file://' + tmp); pg.wait_for_timeout(800)
    res = pg.evaluate(JS, [list(samples), LONG])
    b.close()
if errs: raise SystemExit('page errors: ' + '; '.join(errs))

gains = {}
for name, r in res.items():
    if not r: print(f'{name:12s} no reference, gain 1'); gains[name] = 1; continue
    g = r['g'] * min(1, 1.2 / r['pk'])   # never louder than a 1.2 peak
    gains[name] = round(g, 4)
    print(f'{name:12s} gain {g:6.3f}  peak {r["pk"] * g / r["g"]:.2f}')
open(HTML, 'w', encoding='utf-8').write(BLOCK.sub(lambda m: block(samples, gains), src))
print(f'embedded {len(samples)} sounds, {sum(len(v) for v in samples.values()) / 1e6:.2f} MB of base64')
# the page keeps its recordings as MP3s, to stay small
import subprocess, sys
subprocess.run([sys.executable, os.path.join(ROOT, 'tools', 'mp3.py'), HTML], check=True)
