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
sfx = out.copy(); mix = voice + pad + sfx
f = np.minimum(1, (np.arange(N) / SR - NA + 0.3).clip(0) / 0.6) * np.minimum(1, (TOTAL - np.arange(N) / SR) / 1.2).clip(0)
mix = np.tanh(mix * 1.2) / 1.2; mix *= 0.7 / np.abs(mix).max(); mix *= np.where(np.arange(N) / SR < NA - 0.1, 0.0, 1.0)[:, None]
mix *= np.minimum(1, (TOTAL - np.arange(N) / SR) / 1.2).clip(0)[:, None]
sf.write('v3/public/p2v6/audio.wav', mix[: int(TOTAL * SR)], SR); print('audio ok', round(TOTAL, 2))
