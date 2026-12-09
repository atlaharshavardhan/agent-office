"""Audio mix for the 45 s Short: narration dominant (-4 dB peaks), music -20 dB under speech / -16 dB in the gaps, effects -25..-18 dB."""
import soundfile as sf, numpy as np
SR = 48000; DUR = 45.05; N = int(DUR * SR); t = np.arange(N) / SR
db = lambda x: 10 ** (x / 20)
def sm(a, b, x): x = np.clip((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x)
def load(n): a, sr = sf.read(f'au/{n}.wav'); assert sr == SR; return a
def norm(a, pk): return a * db(pk) / np.abs(a).max()
def put(dst, a, at, g=1.0):
    i = int(at * SR); a = a[max(0, -i):]; i = max(0, i); n = min(len(a), len(dst) - i)
    if n > 0: dst[i:i + n] += a[:n] * g
S2, S3, S4, S5 = 9.05, 18.85, 26.2, 37.2
VO = {'1a': 0.05, '1b': 2.80, '1c': 6.30, '2a': 9.30, '2b': 13.20, '2c': 15.40, '3a': 19.20, '3b': 21.70, '4a': 26.4, '4b': 30.65, '4c': 33.0, '5a': 37.6}
vo = np.zeros((N, 2)); talk = np.zeros(N)
for k, at in VO.items():
    a = norm(load(f'vo_{k}'), -4.0); put(vo, a, at); talk[int(at * SR):int((at + len(a) / SR) * SR)] = 1
    print(k, at, round(at + len(a) / SR, 2))
# ---------- music: Celestial only. The stretch from 104 s is used, where the track's own slow build peaks at the final text. ----------
M0 = 0.0; m = load('ehr')[:N].copy(); m = np.concatenate([m, np.zeros((N - len(m), 2))]) if len(m) < N else m      # Event Horizon Rise, laid from 0 s: it was made to this video's length
def box(x, sec):
    k = int(sec * SR / 2)
    for _ in range(2): c = np.cumsum(np.concatenate([np.full(k, x[0]), x, np.full(k, x[-1])])); x = (c[2 * k:] - c[:-2 * k]) / (2 * k)
    return x
env = 10 * np.log10(box((m.mean(1)) ** 2, 1.6) + 1e-9)                # the track's own loudness over time
# target music level in the narration gaps (dB RMS), scene by scene; all moves are slow ramps
PTS = [(0, -30), (2.4, -22), (4.5, -20.5), (6.3, -19), (8.3, -18.5), (9.1, -21),           # S1: quiet start, rises with the reveal, tension through the hooks, eases before S2
       (13.0, -20.5), (16.6, -18.5), (17.2, -16.5), (18.6, -16.5),                         # S2: soft, builds with the counters, lift on 1 HOUR = 7 YEARS
       (19.6, -21), (25.8, -21),                                                           # S3: pulled back, narration leads
       (26.6, -20), (30.5, -18.5), (34.0, -16.5), (34.9, -15), (36.8, -15.5),              # S4: emotional build as the friend ages, accent on the age comparison
       (37.6, -17), (41.6, -15), (42.3, -14), (43.2, -14), (45.05, -14)]                   # S5: builds to the final line, holds, then the fade below
L = box(np.interp(t, [p[0] for p in PTS], [p[1] for p in PTS]), 0.5)
G = np.minimum(0.5 * (L - env) + 0.5 * (L - env[int(2 * SR):int(30 * SR)].mean()), 14.0)    # half automation, half the track's own dynamics; never boosted more than 14 dB
duck = box(talk, 0.36)
m *= db(G - 5.0)[:, None]                                              # the targets above are meter (peak-ish) levels; this music averages about 8 dB under its peaks
pkenv = np.maximum.reduce([np.abs(m).max(1)]); k = int(0.004 * SR); c = np.cumsum(np.concatenate([np.zeros(k), pkenv, np.zeros(k)])); sm_pk = (c[2 * k:] - c[:-2 * k]) / (2 * k)
ceil = db(-13.0); m *= np.minimum(1.0, ceil / np.maximum(box(np.maximum(sm_pk, 1e-6), 0.05), 1e-6) ** 0.9)[:, None]      # soft limiter: no stray hit jumps out over the voice
m *= db(-6.0 * duck)[:, None]                                       # 6 dB down under the voice: about -24..-20 there, -18..-14 in the gaps
m *= (sm(0, 1.2, t) * (1 - sm(42.7, 45.03, t)))[:, None]              # soft in; smooth 2.3 s fade at the end
# ---------- effects ----------
fx = np.zeros((N, 2))
put(fx, norm(load('softboom'), -18.0), 2.50 - 0.15)                   # Scene 1: soft low impact on the black-hole reveal
wh = load('whoosh'); put(fx, norm(wh, -19.0), S3 + 0.70 - 0.32)       # Scene 3: whoosh as the beam bends through the glass
r = load('rumble'); e = np.ones(len(r)); f = int(1.5 * SR); e[:f] = np.linspace(0, 1, f); e[-f:] = np.linspace(1, 0, f); r = r * e[:, None]
bed = np.zeros((int(9.5 * SR), 2)); put(bed, r, 0); put(bed, r, 2.6)                               # two overlapping passes make one long bed
bed = bed / np.abs(bed).max(); tb = np.arange(len(bed)) / SR
bed *= (db(-27 + 9 * sm(0, 6.3, tb)) * (1 - sm(6.6, 7.6, tb)))[:, None]                             # builds -27 -> -18 dB with the counters, gone by the equation
put(fx, bed, S2 + 1.5)
tk = load('tick'); tk = tk / np.abs(tk).max(); t0, t1 = S4 + 4.1, S4 + 8.7                          # Scene 4: ticking from the first sign of ageing to the comparison
seg = np.concatenate([tk, tk])[int(0.2 * SR):int((0.2 + t1 - t0) * SR)]; ts = np.arange(len(seg)) / SR
seg *= (db(-27 + 9 * sm(0, t1 - t0 - 0.4, ts)) * (1 - sm(t1 - t0 - 0.12, t1 - t0, ts)))[:, None]
put(fx, seg, t0)
b = norm(load('boom'), -18.0); rng = np.random.default_rng(3); L = int(2.6 * SR)                    # Scene 5: soft impact on the final text + long tail
ir = rng.standard_normal((L, 2)) * np.exp(-np.arange(L) / (0.75 * SR))[:, None]; ir /= np.sqrt((ir ** 2).sum(0))
from numpy.fft import rfft, irfft
def conv(x, h): n = len(x) + len(h) - 1; nf = 1 << (n - 1).bit_length(); return irfft(rfft(x, nf) * rfft(h, nf), nf)[:n]
wet = np.stack([conv(b[:, c], ir[:, c]) for c in (0, 1)], 1); wet *= db(-24.0) / np.abs(wet).max()
put(fx, b, S5 + 5.0 - 0.06); put(fx, wet, S5 + 5.0 - 0.06)
fx *= (1 - sm(44.6, 45.05, t))[:, None]
sf.write('stem_ehr.wav', m, SR); sf.write('stem_vo.wav', vo, SR); mix = vo + m + fx; pk = np.abs(mix).max(); print('peaks dB  vo', round(20 * np.log10(np.abs(vo).max()), 1), 'music', round(20 * np.log10(np.abs(m).max()), 1),
      'fx', round(20 * np.log10(np.abs(fx).max()), 1), 'mix', round(20 * np.log10(pk), 1))
if pk > db(-3.0): mix *= db(-3.0) / pk
sf.write('mix_ehr.wav', mix, SR, subtype='PCM_24')
