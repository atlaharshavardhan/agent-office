"""Narration for Scene 1 + Scene 2 (9 s) with Kokoro (free, local), voice am_michael @ 1.1x.
Needs: pip install kokoro-onnx soundfile ; kokoro-v1.0.onnx + voices-v1.0.bin (thewh1teagle/kokoro-onnx releases).
Usage: python make_narration.py MODEL_DIR OUT_WAV
Places each line at its start time on a 9.0 s, 48 kHz timeline and normalises peaks to -4 dBFS.
"""
import sys
import numpy as np
import soundfile as sf
from kokoro_onnx import Kokoro

MODEL_DIR, OUT = sys.argv[1], sys.argv[2]
SR_OUT, TOTAL = 48000, 9.0
VOICE, SPEED = "am_michael", 1.1
LINES = [  # (start seconds, text)
    (0.35, "What if AI chips could use light instead of electricity?"),
    (None, "And this isn't science fiction. Researchers are already making it happen."),  # placed to end at ~8.85 s
]

k = Kokoro(f"{MODEL_DIR}/kokoro-v1.0.onnx", f"{MODEL_DIR}/voices-v1.0.bin")


def trim(x, thr=0.004):
    idx = np.where(np.abs(x) > thr)[0]
    return x[max(0, idx[0] - 240):idx[-1] + 2400] if len(idx) else x


def resample(x, sr_in, sr_out):
    n = int(round(len(x) * sr_out / sr_in))
    return np.interp(np.linspace(0, len(x) - 1, n), np.arange(len(x)), x).astype(np.float32)


track = np.zeros(int(TOTAL * SR_OUT), dtype=np.float32)
for start, text in LINES:
    audio, sr = k.create(text, voice=VOICE, speed=SPEED, lang="en-us")
    a = resample(trim(np.asarray(audio, dtype=np.float32)), sr, SR_OUT)
    dur = len(a) / SR_OUT
    if start is None:
        start = 8.85 - dur
    s = int(start * SR_OUT)
    track[s:s + len(a)] += a[: len(track) - s]
    print(f"{start:5.2f}s -> {start + dur:5.2f}s  ({dur:.2f}s)  {text}")

peak = np.abs(track).max()
track *= (10 ** (-4 / 20)) / peak            # narration peaks at -4 dBFS
# 8 ms fades at the edges
f = int(0.008 * SR_OUT)
track[:f] *= np.linspace(0, 1, f); track[-f:] *= np.linspace(1, 0, f)
sf.write(OUT, track, SR_OUT, subtype="PCM_24")
print("wrote", OUT)
