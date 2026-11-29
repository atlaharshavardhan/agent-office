"""29 Nov: remove dead air from Liam's clips (Harsh: long pauses after 'blink of an eye', at 'ready to travel', ...).
ElevenLabs left long silences INSIDE some clips and after the last word. This trims the silence after the last word to 0.08 s and shortens any inner silence longer than 0.22 s to 0.18 s. Words are never touched (cuts are made in the middle of the silence, with short fades). Originals are kept once as *.raw.wav. Run from internet/."""
import glob, os, shutil, numpy as np, soundfile as sf
SR = 24000
for f in sorted(glob.glob('voice/p2v6liam/*.wav')):
    b = os.path.basename(f)
    if b.endswith(('_s.wav', 'f.wav', '.old.wav', '.raw.wav')) or b in ('w3.wav', 'w5.wav'): continue
    raw = f[:-4] + '.raw.wav'
    if not os.path.exists(raw): shutil.copy(f, raw)
    a, sr = sf.read(raw); e = np.sqrt(np.convolve(a * a, np.ones(240) / 240, 'same')); loud = np.where(e > 0.012)[0]
    a = a[: min(len(a), loud[-1] + int(0.08 * SR))].copy(); a[-480:] *= np.linspace(1, 0, 480); e = e[: len(a)]
    q = e < 0.006; out = []; i = loud[0]; pos = 0; cut = 0.0
    while i < loud[-1]:
        if q[i]:
            j = i
            while j < loud[-1] and q[j]: j += 1
            if (j - i) > int(0.22 * SR):
                keep = int(0.09 * SR); seg1 = a[pos: i + keep].copy(); seg1[-240:] *= np.linspace(1, 0, 240); out.append(seg1); pos = j - keep; a[pos: pos + 240] = a[pos: pos + 240] * np.linspace(0, 1, 240); cut += (j - i - 2 * keep) / SR
            i = j
        else: i += 1
    out.append(a[pos:]); y = np.concatenate(out); sf.write(f, y, SR)
    if cut > 0 or len(y) < len(sf.read(raw)[0]) - 2400: print(b, 'was', round(len(sf.read(raw)[0]) / SR, 2), 'now', round(len(y) / SR, 2))
