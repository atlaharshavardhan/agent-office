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
# ---------- music: 45 s from 13 s in, so its big build arrives with Scene 4; dynamics evened out, then ducked under speech ----------
M0 = 118.4 - 2.5; m = load('music')[int(M0 * SR):int(M0 * SR) + N].copy()      # the track's big lift (118.4 s) lands on the black-hole reveal (2.5 s)
m = norm(m, -16.0); m *= db(3.0 * (1 - sm(2.2, 2.5, t)) + 2.5 * sm(2.4, 2.5, t) * (1 - sm(3.4, 4.4, t)))[:, None]   # quiet lead-in lifted a little; the hit itself pushed for a second
k = int(0.18 * SR); duck = talk
for _ in range(2): c = np.cumsum(np.concatenate([np.zeros(k), duck, np.zeros(k)])); duck = (c[2 * k:] - c[:-2 * k]) / (2 * k)     # two box blurs: smooth ~0.35 s ramps around each line
gain = db(-4.0 * duck * (1 - 0.6 * sm(2.3, 2.5, t) * (1 - sm(3.6, 4.4, t))))      # ducked less for a second so the hit on the reveal is felt
gain *= sm(0, 0.6, t) * (1 - sm(43.0, 45.05, t))                       # in at the start, natural fade under the final text
m *= gain[:, None]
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
mix = vo + m + fx; pk = np.abs(mix).max(); print('peaks dB  vo', round(20 * np.log10(np.abs(vo).max()), 1), 'music', round(20 * np.log10(np.abs(m).max()), 1),
      'fx', round(20 * np.log10(np.abs(fx).max()), 1), 'mix', round(20 * np.log10(pk), 1))
if pk > db(-3.0): mix *= db(-3.0) / pk
sf.write('mix.wav', mix, SR, subtype='PCM_24')
