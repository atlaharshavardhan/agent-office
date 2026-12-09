import sys, soundfile as sf, numpy as np
from kokoro_onnx import Kokoro
k = Kokoro('model/kokoro-v1.0.onnx', 'model/voices-v1.0.bin')
voice, speed = sys.argv[1], float(sys.argv[2])
L = {
 '1a': "Can a massive black hole send you into the future?",
 '1b': "What if just one hour for you... meant years for everyone else?",
 '1c': "And the strangest part? You might not even notice.",
 '2a': "Because near a massive black hole, time itself can slow down.",
 '2b': "For you, just one hour passes.",
 '2c': "But far away on Earth... seven years have passed.",
 '3a': "Why? Glass bends light.",
 '3b': "A black hole bends light too, with gravity. And that gravity bends time.",
 '4a': "Now imagine you have a friend on Earth. Both of you are twenty-five.",
 '4b': "You spend five hours near the black hole.",
 '4c': "But when you return, your friend is sixty... and you're still twenty-five.",
 '5a': "You didn't travel through time... you simply experienced it differently.",
}
tot = 0
for key, t in L.items():
    if len(sys.argv) > 3 and key not in sys.argv[3:]: continue
    a, sr = k.create(t, voice=voice, speed=speed, lang='en-us')
    idx = np.where(np.abs(a) > 0.01)[0]; a = a[max(0, idx[0] - 400): idx[-1] + 2400]
    sf.write(f'vo/{voice}_{key}.wav', a, sr); tot += len(a) / sr
    print(key, round(len(a) / sr, 2), sr)
print('total', round(tot, 2))
