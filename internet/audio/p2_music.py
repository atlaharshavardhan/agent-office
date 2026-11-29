"""Suspense music bed for Part 2 (Harsh 29 Nov: keep the soft pad we have, make it feel like suspense). Made in code, no samples.
A minor: low drone, soft pulsing bass on every half beat (110 bpm), dark pad chords (Am, F, Dm, E), a quiet tick, tension that slowly grows;
at `reveal` seconds it opens into a warm major chord (the photo appears). music(total, reveal) -> stereo float array at 48 kHz."""
import numpy as np
SR = 48000
def music(total, reveal=None, start=0.0):
    n = int(total * SR); t = np.arange(n) / SR; L = np.zeros(n); R = np.zeros(n); midi = lambda m: 440 * 2 ** ((m - 69) / 12); beat = 60 / 110
    def add(sig, at, g=1.0, pan=0.0):
        i = int(at * SR)
        if i >= n or i < 0: return
        j = min(n, i + len(sig)); s = sig[: j - i] * g; L[i:j] += s * np.sqrt(0.5 * (1 - pan)); R[i:j] += s * np.sqrt(0.5 * (1 + pan))
    rev = reveal if reveal is not None else total + 9; grow = np.clip((t - start) / max(1, rev - start), 0, 1)
    # drone: A1 + E2, slowly breathing
    dr = (np.sin(2 * np.pi * 55 * t) + 0.5 * np.sin(2 * np.pi * 82.4 * t) + 0.25 * np.sin(2 * np.pi * 110.2 * t)) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.11 * t)); dr *= (0.5 + 0.5 * grow) * (t < rev) + (t >= rev) * np.exp(-(t - rev) / 1.5).clip(0, 1); L += dr * 0.05; R += dr * 0.05
    # dark pad chords, 8 beats each
    CH = [[57, 60, 64, 69], [53, 57, 60, 65], [50, 53, 57, 62], [52, 56, 59, 64]]; cl = 8 * beat; k = 0
    while start + k * cl < min(total, rev):
        d = cl + 1.2; m = int(d * SR); tt = np.arange(m) / SR; env = np.minimum(1, tt / 1.0) * np.minimum(1, (d - tt) / 1.2).clip(0)
        for q, nt in enumerate(CH[k % 4]): f = midi(nt); add(sum(np.sin(2 * np.pi * f * (1 + dd) * tt) for dd in (-0.004, 0, 0.004)) / 3 * env, start + k * cl, 0.022, (q - 1.5) * 0.45)
        k += 1
    # pulsing bass on every half beat, and a quiet tick on the beat
    m = int(0.24 * SR); tt = np.arange(m) / SR; ROOT = [45, 41, 38, 40]; b = 0; rng = np.random.default_rng(3)
    while start + b * beat / 2 < min(total, rev) - 0.1:
        at = start + b * beat / 2; f = midi(ROOT[int(b // 16) % 4]); g = 0.5 + 0.5 * min(1, (at - start) / max(1, rev - start)); acc = 1.0 if b % 4 == 0 else 0.6
        add((np.sin(2 * np.pi * f * tt) + 0.35 * np.sin(4 * np.pi * f * tt)) * np.minimum(1, tt / 0.008) * np.exp(-tt / 0.09), at, 0.085 * g * acc)
        if b % 2 == 0 and at - start > 4: tk = rng.standard_normal(int(0.03 * SR)) * np.exp(-np.arange(int(0.03 * SR)) / (0.004 * SR)); add(tk, at, 0.012 * g, 0.5 if b % 4 else -0.5)
        b += 1
    # the release at the reveal: a warm A major chord swelling up
    if reveal is not None and reveal < total:
        d = total - reveal + 0.5; m = int(d * SR); tt = np.arange(m) / SR; env = np.minimum(1, tt / 0.5) * np.minimum(1, (d - tt) / 1.5).clip(0)
        for q, nt in enumerate([45, 57, 61, 64, 69, 73]): f = midi(nt); add(sum(np.sin(2 * np.pi * f * (1 + dd) * tt) for dd in (-0.003, 0, 0.003)) / 3 * env, reveal, 0.03, (q - 2.5) * 0.3)
    out = np.stack([L, R], 1); return np.tanh(out * 1.5) / 1.5
if __name__ == '__main__':
    import soundfile as sf
    x = music(24, reveal=19.5); x *= np.minimum(1, np.arange(len(x)) / (0.5 * SR))[:, None]; sf.write('audio/music-suspense-sample.wav', x / np.abs(x).max() * 0.6, SR)
    # the same bed under Liam's first lines, at the level it would have in the video
    import json; T = json.load(open('video/rf6/timeline.json')); v, sr = sf.read('v3/public/p2v6/audio.wav'); a = int(T['NA'] * SR); v = v[a: a + 22 * SR]
    y = music(22); sf.write('audio/music-suspense-with-voice.wav', np.clip(v + y[: len(v)] * 1.0, -1, 1), SR)
