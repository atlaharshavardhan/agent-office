"""Part 2 v6 narration + hook in Liam's voice (ElevenLabs, the approved expressive settings of make_liam_voice.py), one WAV per sentence in voice/p2v6liam/.
Uses Harsh's ElevenLabs allowance (about 1,900 characters). Usage: python make_p2v6_liam.py   (skips sentences already recorded; delete a file to record it again)"""
import json, re, subprocess, sys, numpy as np, soundfile as sf
from pathlib import Path
OUT = Path(__file__).parent / "p2v6liam"; OUT.mkdir(exist_ok=True)
VOICE = "TX3LPaxmHKxFdv7VOQHJ"; SET = {"stability": 0.3, "similarity_boost": 0.8, "style": 0.55, "use_speaker_boost": True}
src = open(Path(__file__).parent.parent / "audio" / "p2v6_cues.py").read()
SC = eval(src[src.index("SC = {") + 5: src.index("\nSP = ")])      # the narration sentences, one place only
HOOK = [("w1", "The moment you hit send,"), ("w2", "the photo pops up on your girlfriend's phone in London."), ("w3", "But how did it travel"), ("w5", "across an entire ocean,"), ("w4", "thousands of kilometres,"), ("w6", "in the blink of an eye?")]
L = [(n, t) for n, t in HOOK] + [(f"{s}.{k}", t) for s, items in SC.items() for k, t in items]
def say(text, prev, nxt, speed):
    body = {"text": text, "model_id": "eleven_multilingual_v2", "voice_settings": {**SET, "speed": speed}, "previous_text": prev, "next_text": nxt}
    r = subprocess.run(["curl", "-sS", "-m", "90", "-f", f"https://api.elevenlabs.io/v1/text-to-speech/{VOICE}?output_format=pcm_24000", "-H", "xi-api-key: dummy", "-H", "Content-Type: application/json", "-d", json.dumps(body)], capture_output=True)
    if r.returncode: raise SystemExit("ElevenLabs request failed: " + r.stderr.decode()[:200])
    a = np.frombuffer(r.stdout, dtype="<i2").astype(np.float64) / 32768; loud = np.where(np.abs(a) > 0.012)[0]
    a = a[max(0, loud[0] - 480): loud[-1] + 1200]; return a * (0.073 / a.std())
chars = 0; lens = {}
for i, (name, text) in enumerate(L):
    f = OUT / f"{name}.wav"
    if not f.exists():
        prev = L[i - 1][1] if i else ""; nxt = L[i + 1][1] if i + 1 < len(L) else ""
        a = say(text, prev, nxt, 1.12); sf.write(f, a, 24000); chars += len(text)
    lens[name] = round(len(sf.read(f)[0]) / 24000, 3)
json.dump(lens, open(OUT / "lengths.json", "w"), indent=1); print("recorded characters:", chars, "sentences:", len(L), "total seconds:", round(sum(lens.values()), 1))
