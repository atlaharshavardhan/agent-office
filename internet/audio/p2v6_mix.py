"""Part 2 v6 sound: the continuous narration + the soft pad (no sound effects). Run after audio/p2v6_timeline.py. Writes v3/public/p2v6/audio.wav (starts at the very beginning of the video; silent during the hook, which carries its own sound)."""
import json, numpy as np, soundfile as sf
SR = 48000; T = json.load(open('video/rf6/timeline.json')); NA = T['NA']; TOTAL = T['TOTAL']
N = int((TOTAL + 1) * SR); out = np.zeros((N, 2))
def place(sig, a, g=1.0, pan=0.0):
    i = int(a * SR); j = min(N, i + len(sig)); s = sig[: j - i] * g; out[i:j, 0] += s * np.sqrt(0.5 * (1 - pan)); out[i:j, 1] += s * np.sqrt(0.5 * (1 + pan))
def load(f):
    a, sr = sf.read(f); a = a if a.ndim == 1 else a.mean(1)
    if sr != SR: a = np.interp(np.linspace(0, len(a), int(len(a) * SR / sr), endpoint=False), np.arange(len(a)), a)
    return a
voice = np.zeros((N, 2)); vo = out
for n, st in T['START'].items(): place(load(f'voice/p2v6/{n}.wav'), NA + st, 1.0)
voice = out.copy(); out[:] = 0
# 29 Nov: Harsh chose the SUSPENSE music (audio/p2_music.py): low drone, pulsing bass, dark chords, tension grows, warm release when the photo appears
import sys; sys.path.insert(0, 'audio'); from p2_music import music
rev = NA + next(x['b'] for x in T['SENT'] if x['id'] == 'n8.d') - 0.5; bed = music((TOTAL + 1), reveal=rev)[:N] * 0.8; out[:len(bed)] += bed
pad = out.copy(); out[:] = 0
for fn, at, g in T.get('SFX', []):   # 29 Nov: a few chosen ElevenLabs sounds (Harsh), kept well under the voice
    x = load(f'audio/sfx/{fn}.mp3'); w = int(0.2 * SR); e = np.sqrt(np.convolve(x * x, np.ones(w) / w, 'same')); x = np.tanh(x * (g / max(1e-6, np.percentile(e, 95))) / 0.9) * 0.9; n = len(x); x *= np.minimum(1, np.arange(n) / (0.02 * SR)) * np.minimum(1, (n - np.arange(n)) / (0.25 * SR)); place(x, NA + at, 1.0)   # g = loudness target (the loud parts of the sound are set to that level, peaks softly limited)
# 29 Nov: two small code-made sounds (no ElevenLabs): her finger TAP on the notification, and a soft warm CHIME when the clean photo appears
seg = {x['id']: x for x in T['SEG']}; rs = np.random.default_rng(11)
nt = seg['nt']; tapT = NA + nt['at'] + (1.35 - nt['a']) / nt['speed']
L = int(0.09 * SR); tt = np.arange(L) / SR; tap = (rs.normal(0, 1, L) * np.exp(-70 * tt) * 0.5 + np.sin(2 * np.pi * 1400 * tt) * np.exp(-45 * tt) + 0.5 * np.sin(2 * np.pi * 2600 * tt) * np.exp(-60 * tt)); place(tap / np.abs(tap).max(), tapT, 0.30)
a2 = seg['ar2']; chimeT = NA + a2['at'] + (10.3 - a2['a']) / a2['speed']
def bell(f, d=1.6): t2 = np.arange(int(d * SR)) / SR; return (np.sin(2 * np.pi * f * t2) + 0.3 * np.sin(4 * np.pi * f * t2) + 0.12 * np.sin(6 * np.pi * f * t2)) * np.minimum(1, t2 / 0.006) * np.exp(-3.2 * t2)
for f, dt, g, pn in ((880, 0.0, 0.10, -0.2), (1108.7, 0.09, 0.09, 0.0), (1318.5, 0.18, 0.09, 0.2), (1760, 0.30, 0.06, 0.0)): place(bell(f), chimeT + dt, g, pn)
print('tap at', round(tapT, 2), 'chime at', round(chimeT, 2)); json.dump({'tap': tapT, 'chime': chimeT}, open('video/rf6/extra_sfx.json', 'w'))
sfx = out.copy(); mix = voice + pad + sfx
f = np.minimum(1, (np.arange(N) / SR - NA + 0.3).clip(0) / 0.6) * np.minimum(1, (TOTAL - np.arange(N) / SR) / 1.2).clip(0)
mix = np.tanh(mix * 1.2) / 1.2; mix *= 0.7 / np.abs(mix).max(); mix *= np.where(np.arange(N) / SR < NA - 0.1, 0.0, 1.0)[:, None]
mix *= np.minimum(1, (TOTAL - np.arange(N) / SR) / 1.2).clip(0)[:, None]
sf.write('v3/public/p2v6/audio.wav', mix[: int(TOTAL * SR)], SR); print('audio ok', round(TOTAL, 2))
