import soundfile as sf, numpy as np, glob, re
def f0(x, sr):
    fr, hop = int(0.04 * sr), int(0.01 * sr); out = []
    for i in range(0, len(x) - fr, hop):
        s = x[i:i + fr] * np.hanning(fr)
        if np.sqrt((s ** 2).mean()) < 0.01: continue
        ac = np.correlate(s, s, 'full')[fr - 1:]; lo, hi = int(sr / 300), int(sr / 60)
        k = lo + np.argmax(ac[lo:hi]); 
        if ac[k] / ac[0] > 0.45: out.append(sr / k)
    return np.array(out)
def feats(fn):
    x, sr = sf.read(fn); x = x / (np.abs(x).max() + 1e-9)
    e = np.array([np.sqrt((x[i:i + 480] ** 2).mean()) for i in range(0, len(x) - 480, 240)]); act = e > 0.03 * e.max()
    p = f0(x, sr); sp = np.abs(np.fft.rfft(x)) ** 2; f = np.fft.rfftfreq(len(x), 1 / sr)
    band = lambda a, b: sp[(f >= a) & (f < b)].sum() / sp[(f >= 60)].sum()
    mel = np.log(np.array([np.abs(np.fft.rfft(x[i:i + 1024] * np.hanning(1024))) for i in range(0, len(x) - 1024, 512)]).mean(0) + 1e-6)
    return dict(dur=len(x) / sr, pause=1 - act.mean(), f0=np.median(p), rng=12 * np.log2(np.percentile(p, 90) / np.percentile(p, 10)),
                body=band(100, 500), pres=band(2000, 5000), air=band(5000, 11000), cent=(sp * f).sum() / sp.sum(), mel=mel)
words = {'presenter': [11, 8, 8], 'jarvis': [9, 12, 10]}
rows = {}
for fn in sorted(glob.glob('*_1.wav')):
    role, name, _ = fn[:-4].split('_'); F = [feats(f'{role}_{name}_{k}.wav') for k in '123']; F1b = feats(f'{role}_{name}_1b.wav')
    wps = sum(words[role]) / sum(d['dur'] * (1 - d['pause']) for d in F)
    cons_f0 = abs(12 * np.log2(F1b['f0'] / F[0]['f0'])); cons_dur = abs(F1b['dur'] / F[0]['dur'] - 1) * 100; cons_tim = np.abs(F1b['mel'] - F[0]['mel']).mean()
    m = lambda k: np.mean([d[k] for d in F])
    rows[(role, name)] = (m('f0'), m('rng'), wps, m('pause') * 100, m('body') * 100, m('pres') * 100, m('air') * 100, m('cent'), cons_f0, cons_dur, cons_tim)
print(f"{'role':9} {'voice':7} {'F0Hz':>5} {'range_st':>8} {'words/s':>7} {'pause%':>6} {'body%':>6} {'pres%':>6} {'air%':>5} {'centHz':>6} | {'take2_dF0st':>11} {'take2_dDur%':>11} {'timbre_d':>8}")
for (r, n), v in rows.items(): print(f"{r:9} {n:7} {v[0]:5.0f} {v[1]:8.1f} {v[2]:7.2f} {v[3]:6.0f} {v[4]:6.1f} {v[5]:6.1f} {v[6]:5.1f} {v[7]:6.0f} | {v[8]:11.2f} {v[9]:11.1f} {v[10]:8.2f}")
