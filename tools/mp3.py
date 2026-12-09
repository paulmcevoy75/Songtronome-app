#!/usr/bin/env python3
"""Turn the WAVs embedded in web/Songtronome.html (SAMPLES and VOICE) into high-quality MP3s, to make the file smaller.

Usage: python tools/mp3.py [path/to/Songtronome.html]      (needs ffmpeg with libmp3lame on the PATH)

Only WAV entries are converted, so running it again does nothing. samples/calibrate.py writes WAVs and runs this
script at the end.

MP3 adds silence at the start (encoder delay) and the end (padding), and not every browser removes it. So for each
sample SAMPLE_META keeps [sample rate, length in samples, onset]: the page decodes the MP3 at that rate, finds the onset
(the first sample at 10 % of the peak) and cuts the decoded sound so the onset lands where it was in the WAV and the
length is exact. Clicks stay on time and loops (tanpura, drones) keep their length. Voices need no metadata: loadVoice
already lines each word up by its p-centre, which absorbs the delay.
"""
import base64, json, os, re, struct, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HTML = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'web', 'Songtronome.html')
QUALITY = '1'          # LAME VBR quality (0 = best, 9 = smallest); 1 is high quality
ONSET = 0.1            # onset threshold, as a fraction of the peak (the page uses the same value)


def wav_info(u):
    """(rate, samples) from a mono 16-bit WAV, or None if it isn't one."""
    if u[:4] != b'RIFF' or u[8:12] != b'WAVE': return None
    p, rate, pcm = 12, 0, None
    while p + 8 <= len(u):
        cid, ln = u[p:p + 4], struct.unpack('<I', u[p + 4:p + 8])[0]
        if cid == b'fmt ':
            ch, rate, bits = struct.unpack('<H', u[p + 10:p + 12])[0], struct.unpack('<I', u[p + 12:p + 16])[0], struct.unpack('<H', u[p + 22:p + 24])[0]
            assert ch == 1 and bits == 16, 'expected mono 16-bit'
        if cid == b'data':
            pcm = u[p + 8:p + 8 + ln]; break
        p += 8 + ln + (ln & 1)
    n = len(pcm) // 2
    x = struct.unpack('<%dh' % n, pcm[:2 * n])
    peak = max((abs(v) for v in x), default=0)
    onset = next((i for i, v in enumerate(x) if abs(v) >= ONSET * peak), 0) if peak else 0
    return rate, n, onset


def to_mp3(u, tmp):
    src, dst = os.path.join(tmp, 'in.wav'), os.path.join(tmp, 'out.mp3')
    open(src, 'wb').write(u)
    subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', src, '-c:a', 'libmp3lame', '-q:a', QUALITY, '-ac', '1', dst], check=True)
    return open(dst, 'rb').read()


def main():
    s = open(HTML, encoding='utf-8').read()
    before = len(s)
    tmp = tempfile.mkdtemp()
    count = 0

    def conv(b64):
        nonlocal count
        u = base64.b64decode(b64); info = wav_info(u)
        if not info: return b64, None
        count += 1
        return base64.b64encode(to_mp3(u, tmp)).decode(), list(info)

    # recorded sounds
    m = re.search(r'/\*SAMPLES-BEGIN\*/const SAMPLES = (\{.*?\}), SAMPLE_GAIN = (\{.*?\})(?:, SAMPLE_META = (\{.*?\}))?;/\*SAMPLES-END\*/', s, re.S)
    assert m, 'no SAMPLES block'
    samples, gains, meta = json.loads(m.group(1)), m.group(2), json.loads(m.group(3) or '{}')
    for k in samples:
        samples[k], info = conv(samples[k])
        if info: meta[k] = info
    meta = {k: v for k, v in meta.items() if k in samples}
    block = ('/*SAMPLES-BEGIN*/const SAMPLES = ' + json.dumps(samples, separators=(',', ':')) + ', SAMPLE_GAIN = ' + gains
             + ', SAMPLE_META = ' + json.dumps(meta, separators=(',', ':')) + ';/*SAMPLES-END*/')
    s = s[:m.start()] + block + s[m.end():]

    # spoken counts
    m = re.search(r'const VOICE = (\{.*?\});\n', s)
    assert m, 'no VOICE'
    voice = json.loads(m.group(1))
    for d in voice.values():
        for w in d: d[w] = conv(d[w])[0]
    s = s[:m.start()] + 'const VOICE = ' + json.dumps(voice, separators=(',', ':')) + ';\n' + s[m.end():]

    with open(HTML, 'w', encoding='utf-8') as f: f.write(s)
    print(f'{count} WAVs converted to MP3; {before / 1e6:.1f} MB -> {len(s) / 1e6:.1f} MB')


if __name__ == '__main__':
    main()
