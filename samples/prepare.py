#!/usr/bin/env python3
"""Turn the chosen source recordings into the short mono WAVs the app embeds.

Each sound: summed to mono, resampled to 32 kHz, trimmed to start 1 ms before the hit, cut where it has died away
(or at a maximum length), faded out, and peak-normalised to 0.5. The loudness is matched to the old synthesized
sound later, by calibrate.py, which writes the final gains.

Usage: prepare.py VCSL_DIR BIGRUSTY_DIR NAAD_DIR MORE_DIR   (writes samples/wav/*.wav)
BIGRUSTY_DIR is a clone of sfzinstruments/karoryfer.big-rusty-drums; MORE_DIR holds clones of VSCO-2-CE and the
Karoryfer bass and cowsynth repos (see SOURCES.md).
Sources and licences: see SOURCES.md (all CC0 / public domain).
"""
import sys, os, subprocess, glob, wave
import numpy as np

SR = 32000
V, S, N = sys.argv[1], sys.argv[2], sys.argv[3]
R = sys.argv[4] if len(sys.argv) > 4 else None
# riq_X and riq_x would be one file on Windows/macOS, so riq_X is stored as riq_X_loud.wav
FILE = {'riq_X': 'riq_X_loud'}
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'wav')
os.makedirs(OUT, exist_ok=True)

vi, vm = 'Idiophones/Struck Idiophones/', 'Membranophones/Struck Membranophones/'
# name: (library, path, max seconds)
MAP = {
  # drum kit (SM Drums, public domain)
  # drum kit: Karoryfer Big Rusty Drums (CC0), close mics mixed with the overheads; (folder, mics, velocity layer 0-1, round robin)
  'kit_kick':    ('B', ('kick_24/kick', {'kick': 1, 'oh': 0.35}, 0.75, 1), 0.6),
  'kit_snare':   ('B', ('snare_14/center', {'top': 1, 'btm': 0.25, 'oh': 0.4}, 0.7, 1), 0.5),
  'kit_rim':     ('B', ('snare_14/sidestick', {'top': 1, 'oh': 0.3}, 0.75, 1), 0.25),
  'kit_hat':     ('B', ('hihat_14/tc', {'cl': 1, 'oh': 0.4}, 0.7, 1), 0.25),
  'kit_openhat': ('B', ('hihat_14/open', {'cl': 1, 'oh': 0.4}, 0.7, 1), 0.8),
  'kit_pedal':   ('B', ('hihat_14/chik', {'cl': 1, 'oh': 0.4}, 0.75, 1), 0.2),
  'kit_ride':    ('B', ('ride_22/rd', {'cl': 1, 'oh': 0.5}, 0.7, 1), 2.5),
  'kit_ride2':   ('B', ('ride_22/rd', {'cl': 1, 'oh': 0.5}, 0.7, 2), 2.5),
  'kit_crash':   ('B', ('crash_17/cr', {'cl': 1, 'oh': 0.5}, 0.7, 1), 2.6),
  'tom_h':       ('B', ('tom_14/center', {'cl': 1, 'oh': 0.4}, 0.7, 1), 0.8),
  'tom_l':       ('B', ('tom_18/center', {'cl': 1, 'oh': 0.4}, 0.7, 1), 0.9),
  'tom_f':       ('B', ('tom_22/center', {'cl': 1, 'oh': 0.4}, 0.7, 1), 1.0),
  'rim':         ('B', ('snare_14/sidestick', {'top': 1, 'oh': 0.3}, 0.75, 2), 0.25),
  # hand percussion (Versilian Community Sample Library, CC0)
  'clap':     ('V', vi + 'Claps/SoloClap_vl3.wav', 0.3),
  'palma':    ('V', vi + 'Claps/Clap_rr2.wav', 0.35),
  'palma2':   ('V', vi + 'Claps/Clap_rr3.wav', 0.35),
  'cajon_b':  ('V', vi + 'Cajon/Cajon_hit3_f_rr1.wav', 0.5),
  'cajon_s':  ('V', vi + 'Cajon/Cajon_hit1_f_rr1.wav', 0.4),
  'nudillo':  ('V', vi + 'Cajon/Cajon_hit1_mp_rr1.wav', 0.3),
  'clave':    ('V', vi + 'Claves/Claves1_Hit_v2_rr1_Mid.wav', 0.3),
  'kit_clave':('V', vi + 'Claves/Claves1_Hit_v3_rr1_Mid.wav', 0.3),
  'camp_l':   ('V', vi + 'Cowbells/Cowbell1_Hit_v3_rr1_Mid.wav', 0.6),
  'camp_h':   ('V', vi + 'Cowbells/Cowbell2_Normal_v3_rr1_Mid.wav', 0.6),
  'bbell_l':  ('V', vi + 'Cowbells/Cowbell1_Muted_v3_rr1_Mid.wav', 0.3),
  'bbell_h':  ('V', vi + 'Cowbells/Cowbell2_Muted_v3_rr1_Mid.wav', 0.3),
  'kit_cowbell': ('V', vi + 'Cowbells/Cowbell1_Hit_v3_rr1_Mid.wav', 0.6),
  'ago_h':    ('V', vi + 'Agogo Bells/Agogo_High_v2_rr1_Mid.wav', 0.6),
  'ago_l':    ('V', vi + 'Agogo Bells/Agogo_Low_v2_rr1_Mid.wav', 0.6),
  'kit_bell': ('V', vi + 'Agogo Bells/Agogo_High_v3_rr1_Mid.wav', 0.6),
  'conga_o':  ('V', vm + 'Conga/Conga_HitN_v2_rr1_Sum.wav', 0.7),
  'conga_s':  ('V', vm + 'Conga/Quinto_HitN_v3_rr1_Sum.wav', 0.5),
  'conga_h':  ('V', vm + 'Conga/Conga_HitFM_v1_rr1_Sum.wav', 0.3),
  'conga_b':  ('V', vm + 'Conga/Tumba_HitN_v3_rr1_Sum.wav', 0.8),
  'bongo_h':  ('V', vm + 'Bongos/BongoH_Hit1_v2_rr1_Mid.wav', 0.5),
  'bongo_l':  ('V', vm + 'Bongos/BongoL_Hit1_v2_rr1_Mid.wav', 0.6),
  'bongo_x':  ('V', vm + 'Bongos/BongoH_HitMuted1_v2_rr1_Mid.wav', 0.25),
  'guiro_s':  ('V', vi + 'Guiro/Guiro_Hit_rr1_Mid.wav', 0.3),
  'maraca':   ('V', vi + 'Shaker, Small/Mid_Shaker_Slap_rr1.wav', 0.25),
  'ganza':    ('V', vi + 'Shaker, Small/Mid_ShakerHighFaster_Down_rr1.wav', 0.2),
  'shek':     ('V', vi + 'Cabasa/Cabasa1_Hit_rr1_Mid.wav', 0.3),
  'shek_b':   ('V', vi + 'Shaker, Large/LShaker_Hit_rr1_Mid.wav', 0.3),
  'tri_o':    ('V', vi + 'Triangles/Triangle1_Hit_v2_rr1_Mid.wav', 1.6),
  'tri_x':    ('V', vi + 'Triangles/Triangle1_HitM_v1_rr2_Mid.wav', 0.2),
  'pand_j':   ('V', vi + 'Tambourine 1/Tamb1_Shake_rr1_Mid.wav', 0.25),
  'riq_X':    ('V', vi + 'Tambourine 1/Tamb1_Hit_v2_rr1_Mid.wav', 0.4),
  'riq_x':    ('V', vi + 'Tambourine 2/Tamb2_Hit_v1_rr1_Mid.wav', 0.3),
  'darb_D':   ('V', vm + 'Darbuka/Darbuka_1_hit_vl2_rr1.wav', 0.8),
  'darb_T':   ('V', vm + 'Darbuka/Darbuka_2_hit_vl2_rr1.wav', 0.35),
  'darb_k':   ('V', vm + 'Darbuka/Darbuka_3_hit_vl2_rr1.wav', 0.3),
  'def_D':    ('V', vm + 'Frame Drum/HDrumL_Hit_v2_rr1_Sum.wav', 0.9),
  'def_T':    ('V', vm + 'Frame Drum/HDrumS_HitMuted_v2_rr1_Sum.wav', 0.3),
  'ting':     ('V', vi + 'Finger Cymbals/Fing_Cymb.wav', 1.6),
  'sp_wood':  ('V', vi + 'Woodblock/wood_click_mp.wav', 0.2),
  # tabla (Naad by Oormi Creations, MIT licence); all from one tabla tuned near 309 Hz, retuned to Sa in the app
  'na':       ('N', 'Bol/Na/Na07.wav', 0.9),
  'tin':      ('N', 'Bol/Tin/Tin05.wav', 1.1),
  'tun':      ('N', 'Bol/Tun/Tun06.wav', 1.3),
  'ti':       ('N', 'Bol/Ti/Ti03.wav', 0.4),
  'ge':       ('N', 'Bol/Ge/Ge03.wav', 1.1),
  'ke':       ('N', 'Bol/Ke/Ke07.wav', 0.3),
  # tanpura: one whole cycle (Pa, Sa, Sa, low Sa; Sa = C3, about 131.4 Hz) kept whole as a loop, at 22.05 kHz
  'tanpura':  ('N', 'Bol/Acc/Tanpura_SaPa_G.wav', None),
}

def load(p):
    raw = subprocess.run(['ffmpeg', '-loglevel', 'error', '-i', p, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32).astype(np.float64)

def brd(spec):
    # one Big Rusty hit: the chosen velocity layer and round robin, every listed microphone mixed to mono
    art, mics, vel, rr = spec; base = os.path.join(S, 'Samples', art); out = None
    for mic, g in mics.items():
        files = glob.glob(os.path.join(base, mic, '*_rr%d.flac' % rr))
        layers = sorted({int(f.rsplit('_vl', 1)[1].split('_')[0]) for f in files})
        vl = layers[min(len(layers) - 1, max(0, round(vel * (len(layers) - 1))))]
        f = [f for f in files if '_vl%d_' % vl in f][0]; x = load(f) * g
        out = x if out is None else (np.pad(out, (0, max(0, len(x) - len(out)))) + np.pad(x, (0, max(0, len(out) - len(x)))))
    return out

def find(lib, rel):
    base = {'V': V, 'S': S, 'N': N}[lib]
    p = os.path.join(base, rel)
    if os.path.exists(p): return p
    hits = glob.glob(os.path.join(base, '**', os.path.basename(rel)), recursive=True)
    if not hits: raise FileNotFoundError(rel)
    return hits[0]

for name, (lib, rel, mx) in MAP.items():
    if mx is None:   # a loop: no trimming; the last 60 ms are blended into the start so it goes round smoothly
        LSR = 22050; raw = subprocess.run(['ffmpeg', '-loglevel', 'error', '-i', find(lib, rel), '-ac', '1', '-ar', str(LSR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout
        x = np.frombuffer(raw, dtype=np.float32).astype(np.float64); x -= x.mean(); n = int(0.06 * LSR)
        r = np.linspace(0, 1, n); x[:n] = x[:n] * r + x[-n:] * (1 - r); x = x[:-n]; x *= 0.5 / np.abs(x).max()
        with wave.open(os.path.join(OUT, FILE.get(name, name) + '.wav'), 'wb') as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(LSR); w.writeframes((x * 32767).astype('<i2').tobytes())
        print(f'{name:12s} {len(x) / LSR:5.2f} s  {os.path.basename(rel)} (loop)'); continue
    x = brd(rel) if lib == 'B' else load(find(lib, rel)); x -= x.mean()
    a = np.abs(x); pk = a.max()
    i0 = max(0, int(np.argmax(a > pk * 0.02)) - SR // 1000)
    x = x[i0:]
    # where it has died away: the smoothed envelope stays below -50 dB of the peak
    env = np.convolve(np.abs(x), np.ones(160) / 160, mode='same')
    quiet = np.where(env > pk * 10 ** (-50 / 20))[0]
    end = min(len(x), int(mx * SR), (quiet[-1] + SR // 100) if len(quiet) else len(x))
    x = x[:end].copy()
    fo = min(len(x) // 3, int(0.03 * SR)); x[-fo:] *= np.linspace(1, 0, fo) ** 2
    x *= 0.5 / np.abs(x).max()
    with wave.open(os.path.join(OUT, FILE.get(name, name) + '.wav'), 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x * 32767).astype('<i2').tobytes())
    print(f'{name:12s} {len(x) / SR:5.2f} s  {rel[0] if lib == "B" else os.path.basename(rel)}')

# ---- basses (one-shots, 22.05 kHz) and drone sustains (loops, 22.05 kHz) from MORE_DIR; the number is the MIDI note ----
if R:
    LSR = 22050
    def load22(p): return np.frombuffer(subprocess.run(['ffmpeg', '-loglevel', 'error', '-i', p, '-ac', '1', '-ar', str(LSR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout, dtype=np.float32).astype(np.float64)
    def write(name, x):
        with wave.open(os.path.join(OUT, FILE.get(name, name) + '.wav'), 'wb') as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(LSR); w.writeframes((x * 32767).astype('<i2').tobytes())
    sb, db, gb = 'karoryfer.sneakybass/Samples/finger/sneakybass_', 'karoryfer.black-and-blue-basses/Samples/darkblack/reg/darkblack_', 'karoryfer.growlybass/sustain/'
    BASS = {'bu': [(28, sb + 'e2_finger_rr1'), (33, sb + 'a2_finger_rr1'), (38, sb + 'd3_finger_rr1'), (43, sb + 'g3_finger_rr1'), (48, sb + 'c4_finger_rr1'), (53, sb + 'f4_finger_rr1')],
            'be': [(28, db + 'e2_f_rr1'), (33, db + 'a2_f_rr1'), (38, db + 'd3_f_rr1'), (43, db + 'g3_f_rr1'), (48, db + 'c4_f_rr1'), (53, db + 'f4_f_rr1')],
            'bj': [(28, gb + 'e2_f_rr1'), (33, gb + 'a2_f_rr1'), (39, gb + 'eb3_f_rr1'), (42, gb + 'gb3_f_rr1'), (48, gb + 'c4_f_rr1'), (51, gb + 'eb4_f_rr1')]}
    for kind, notes in BASS.items():
        for midi, rel in notes:
            x = load22(os.path.join(R, rel + '.wav')); x -= x.mean(); a = np.abs(x); pk = a.max(); i0 = max(0, int(np.argmax(a > pk * 0.03)) - LSR // 1000)
            x = x[i0:i0 + int(1.5 * LSR)].copy(); fo = int(0.25 * LSR); x[-fo:] *= np.linspace(1, 0, fo) ** 2; x *= 0.5 / np.abs(x).max()
            write(f'{kind}_{midi}', x); print(f'{kind}_{midi:<8d} {len(x) / LSR:5.2f} s  {os.path.basename(rel)}')
    vc, vv, og, cw = 'VSCO-2-CE/Strings/Cello Section/susvib/susvib_', 'VSCO-2-CE/Strings/Viola Section/susvib/ViolaEns_susvib_', 'VCSL/Aerophones/Edge-blown Aerophones/Pipe Organ/Quiet/NT5_Man3Quiet_', 'karoryfer.cowsynth/natural/'
    LOOPS = {'dc': [(36, vc + 'C1_v3_1'), (43, vc + 'G1_v3_1'), (50, vc + 'D2_v3_1'), (57, vc + 'A2_v3_1'), (64, vc + 'E3_v3_1')],
             'dv': [(48, vv + 'C2_v2_1'), (55, vv + 'G2_v2_1'), (62, vv + 'D3_v2_1'), (69, vv + 'A3_v2_1')],
             'do': [(36, og + 'C1_rr1'), (42, og + 'F#1_rr1'), (48, og + 'C2_rr1'), (54, og + 'F#2_rr1'), (60, og + 'C3_rr1')],
             'dp': [(43, cw + 'g2'), (45, cw + 'a2')]}
    for kind, notes in LOOPS.items():
        for midi, rel in notes:
            x = load22(os.path.join(R, rel + '.wav')); x -= x.mean()
            st, ln, xf = int(1.2 * LSR), int(2.6 * LSR), int(0.5 * LSR)   # a steady stretch, then its end blended into its start
            seg = x[st:st + ln + xf].copy(); r = np.sqrt(np.linspace(0, 1, xf)); seg[:xf] = seg[:xf] * r + seg[ln:ln + xf] * np.sqrt(1 - r ** 2); seg = seg[:ln]
            seg *= 0.5 / np.abs(seg).max(); write(f'{kind}_{midi}', seg); print(f'{kind}_{midi:<8d} {len(seg) / LSR:5.2f} s  {os.path.basename(rel)} (loop)')
