"""Part 2 v6 (tight): records the narration sentence by sentence (Kokoro am_michael), trims every silence, joins with very short gaps,
then builds the master timeline from the real sentence times (no hand-typed cues).  Run from internet/:  python audio/p2v6_cues.py [speed]
Writes voice/p2v6/n*.wav, video/rf6/timeline.json, v3/src/v4/p2v6-timeline.ts, v3/public/p2v6 links."""
import json, os, sys, numpy as np, soundfile as sf
from kokoro_onnx import Kokoro
SPEED = float(sys.argv[1]) if len(sys.argv) > 1 else 1.18; SR = 24000; GAP_S, GAP_C, GAP_N = 0.06, 0.03, 0.06   # 29 Nov: target 1 min 20 s overall (Harsh): slightly smaller gaps
SC = {
 'n1': [('a', "First, your phone converts the photo into digital data."), ('b', "Millions of ones and zeros."), ('c1', "Then, it encrypts that data,"), ('c2', "so if anyone intercepts it, all they see is scrambled data.")],
 'n2': [('a', "Next, the data is split into thousands of tiny packets."), ('b', "Each packet carries information about where it's going, where it came from, and how it fits into the original data."), ('c', "And now, they're ready to travel.")],
 'n3': [('a', "Radio waves carry them to a nearby mobile tower."), ('b', "From there, the data travels as pulses of light through a fibre-optic cable beneath the street.")],
 'n4': [('a', "Along the way, routers read the addresses and decide where to send each packet next."), ('b', "If one route is congested, they can take another."), ('c', "But eventually, the land ends, and the cable disappears beneath the ocean.")],
 'n5': [('a', "Down here, your photo is nothing but pulses of light."), ('b', "The cable is as thin as a garden hose."), ('c', "And at its core: glass fibres, thinner than a human hair.")],   # 29 Nov: shore > seabed light > cable (5 s, layers snap open in the pause) > repeater
 'n6': [('a', "Every 60 to 100 kilometres, a repeater amplifies the signal, keeping it strong across the ocean.")],
 'n7': [('a', "Almost all intercontinental internet traffic travels through cables like these."), ('b', "But what happens if a ship's anchor cuts one?"), ('c', "The network can reroute the data through another cable.")],
 'n8': [('a', "Once the data reaches London, it travels to a mobile tower, which sends it to her phone as radio waves."), ('b', "The packets may arrive out of order,"), ('b2', "but they're put back into the correct sequence."), ('c', "If any are missing, they're requested again."), ('d', "Finally, her phone decrypts the data, and the photo appears.")],
 'n9': [('a', "All of this can happen in the blink of an eye.")],
 'n10': [('a', "Follow for more.")]}
SP = {'n9': 1.0, 'n10': 1.0}   # 29 Nov: 95 s cut: the last line at normal speed
k = None if os.environ.get('P2VOICE', 'liam') == 'liam' else Kokoro('/tmp/kokoro-models/kokoro-v1.0.onnx', '/tmp/kokoro-models/voices-v1.0.bin')
LIAM = os.environ.get('P2VOICE', 'liam') == 'liam'; _K = {t: f'{n}.{q}' for n, items in SC.items() for q, t in items}   # 29 Nov: Harsh chose Liam (ElevenLabs, expressive); sentences are pre-recorded by voice/make_p2v6_liam.py
def synth(t, sp):
    if LIAM:   # 2% faster (not audible as a change) towards the 80 s target
        import subprocess, io; raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', f'voice/p2v6liam/{_K[t]}.wav', '-af', 'atempo=1.02', '-f', 'wav', '-'], capture_output=True).stdout; a, sr = sf.read(io.BytesIO(raw)); return a * (0.068 / a.std()), sr
    a, sr = k.create(t, voice='am_michael', speed=sp, lang='en-us'); a = a if a.ndim == 1 else a.mean(1)
    e = np.convolve(np.abs(a), np.ones(int(.01 * sr)) / int(.01 * sr), 'same'); idx = np.where(e > 0.012)[0]
    return a[max(0, idx[0] - int(.015 * sr)):idx[-1] + int(.03 * sr)], sr
S = {}; E = {}; t = 0.0; words = 0; total_voice = 0.0; os.makedirs('voice/p2v6', exist_ok=True); SCN = {}
for n, items in SC.items():
    parts = []; pos = 0.0
    for q, (key, text) in enumerate(items):
        a, sr = synth(text, SP.get(n, SPEED)); assert sr == SR
        S[(n, key)] = t + pos; E[(n, key)] = t + pos + len(a) / SR; parts.append(a); pos += len(a) / SR; total_voice += len(a) / SR; words += len(text.split())
        gap = (GAP_C if text.endswith(',') else GAP_S);   # 29 Nov: no extra silence before the fibre line (it is spoken while the layers open)
        parts.append(np.zeros(int(gap * SR))); pos += gap
    wav = np.concatenate(parts[:-1]); sf.write(f'voice/p2v6/{n}.wav', wav, SR); SCN[n] = (t, t + len(wav) / SR); t += len(wav) / SR + GAP_N
print('words', words, 'voice seconds', round(total_voice, 2), 'wpm (speech only)', round(words / total_voice * 60), 'end', round(t, 2), 'wpm incl gaps', round(words / t * 60))
s_ = lambda n, q: S[(n, q)]; e_ = lambda n, q: E[(n, q)]
NA = 7.78; HOOK = 7.9; FADE = 0.12; R, R6 = 'rf', 'rf6'   # as in v12
cutT = s_('n7', 'b') + 0.55 * (e_('n7', 'b') - s_('n7', 'b'))
tw_end = s_('n8', 'a') + 0.58 * (e_('n8', 'a') - s_('n8', 'a'))
arS = s_('n8', 'b') - 0.3; decT = s_('n8', 'd') + 0.9
L9 = e_('n9', 'a') - s_('n9', 'a'); blinkT = s_('n9', 'a') + 0.64 * L9 + 0.1
sp2 = 4.25 / (blinkT - decT); ar_end = blinkT + 1.15 / sp2
en_at = ar_end - 0.1
EN_LEN = 2.7   # 30 Nov: the 'congested route' line is back, Harsh accepts about 1:23
# (id, group, folder, file, off, src a, src b, at, end)
RAW = [
 ('s1', 's1', R6, 's1n', 0.1333, 0.1333, 3.53, 0.0, s_('n1', 'b')),
 ('bw1', 'bw', R6, 'bw', 0, 0.0, 2.0, s_('n1', 'b'), s_('n1', 'c1')),      # the photo becomes a wall of ones and zeros
 ('bw2', 'bw', R6, 'bw', 0, 2.0, 4.0, s_('n1', 'c1'), s_('n1', 'c2')),   # the gold lock snaps shut on it
 ('bw3', 'bw', R6, 'bw', 0, 4.0, 6.22, s_('n1', 'c2'), s_('n2', 'a')),      # same gold wall, now scrambled: the lens and the eye find nothing to see (replaces the blue lens shot)
 ('pb', 'pb', R6, 'pbn', 0, 0.0, 9.0, s_('n2', 'a'), s_('n2', 'c') - 0.7),   # 29 Nov: ends right after the ENCRYPTED stamp, the tower starts 0.7 s before 'And now' (no held card)   # ONE shot: break, float, one packet picked, it opens in gold with its details (no separate card clip)
 ('tw1', 'tw1', R6, 'tw1', 0, 0.0, 5.1, s_('n2', 'c') - 0.7, s_('n3', 'b')),
 ('ug', 'ug', R6, 'ug', 0.6, 0.6, 8.7, s_('n3', 'b'), s_('n4', 'a')),
 ('rt', 'rt', R6, 'rt', 0, 1.5, 11.95, s_('n4', 'a'), s_('n4', 'c')),   # the 'congested route' line is cut (95 s plan), so the scene ends before the red busy link
 ('sh', 'sh', R6, 'shn', 0, 0.0, 4.82, s_('n4', 'c'), s_('n5', 'a')),
 ('sbb', 'sbb', R6, 'sbs', 3.0, 3.0, 7.2, s_('n5', 'a'), s_('n5', 'b')),
 ('cb1', 'cb', R6, 'cbf', 0, 0.0, 1.6, s_('n5', 'b'), e_('n5', 'b')),         # the hose, while the line is spoken
 ('cb2', 'cb', R6, 'cbf', 0, 1.6, 5.22, e_('n5', 'b'), s_('n6', 'a')),         # layers snap open in the pause, then the glass fibres
 ('rp', 'rp', R6, 'rp', 0, 0.5, 7.5, s_('n6', 'a'), s_('n7', 'a')),
 ('gc1', 'gc', R6, 'gcn', 0, 0.0, 6.7, s_('n7', 'a'), cutT),
 ('gc2', 'gc', R6, 'gcn', 0, 6.7, 10.6, cutT, s_('n8', 'a')),
 ('tw', 'tw', R6, 'tw', 0, 0.0, 3.5, s_('n8', 'a'), tw_end),
 ('nt', 'nt', R6, 'ntn', 0, 0.3, 1.95, tw_end, arS),
 ('ar1', 'ar', R6, 'arn', 0, 0.0, 7.9, arS, decT),
 ('ar2', 'ar', R6, 'arn', 0, 7.9, 13.15, decT, ar_end),
 ('en', 'en', R6, 'enn', 0, 0.0, EN_LEN, en_at, en_at + EN_LEN)]   # the locked end card; its length fills the video to exactly 80 s (between 2.0 and 3.0 s)
segs = []; seen = set(); os.makedirs('v3/public/p2v6', exist_ok=True)
for cid, grp, folder, name, off, a, b, at, end in RAW:
    assert end > at, (cid, at, end)
    link = f'v3/public/p2v6/{name}.mp4'
    if not os.path.lexists(link): os.symlink(os.path.abspath(f'video/{folder}/{name}.mp4'), link)
    segs.append(dict(id=cid, group=grp, folder=folder, file=f'p2v6/{name}.mp4', off=off, a=round(a, 4), b=round(b, 4), at=round(at, 4), end=round(end, 4), speed=round((b - a) / (end - at), 4), fade=grp not in seen)); seen.add(grp)
TOTAL = NA + RAW[-1][8]
START = {n: round(v[0], 4) for n, v in SCN.items()}; START['n10'] = round(en_at + 0.3, 4); S[('n10', 'a')] = en_at + 0.3; E[('n10', 'a')] = en_at + 0.3 + (e_('n10', 'a') - s_('n10', 'a'))
# the n10 line must start exactly when the end card text appears: shift its wav start in the mix (kept in START)
LEN = {n: round(v[1] - v[0], 4) for n, v in SCN.items()}
SENT = [dict(id=f'{n}.{q}', text=text, a=round(S[(n, q)], 3), b=round(E[(n, q)], 3)) for n, items in SC.items() for q, text in items]
d1 = s_('n1', 'c2') - s_('n1', 'c1')
SFX = [('5-encrypt', s_('n1', 'c1') + 0.31 * d1, 0.12), ('3-packets-split', s_('n2', 'a') + 0.85, 0.12), ('2-light-travel', s_('n5', 'a') + 0.1, 0.09), ('8-beam-bright', s_('n5', 'a') - 0.1, 0.03), ('6-cable-cut', cutT - 0.05, 0.10), ('4-packets-arrange', arS + 0.5, 0.11)]   # 29 Nov: all sounds about doubled (Harsh could not hear them); the seabed beam also gets the new whoosh   # (file in audio/sfx, time after the hook, LOUDNESS target: the voice is about 0.11). 29 Nov: Harsh could not hear them at all, they were 15 to 20 dB under the voice
out = dict(SFX=[(f, round(a, 3), g) for f, a, g in SFX], NA=NA, HOOK=HOOK, FADE=FADE, TOTAL=round(TOTAL, 3), START=START, LEN=LEN, SEG=segs, SENT=SENT)
open('v3/src/v4/p2v6-timeline.ts', 'w').write('export default ' + json.dumps(out, indent=1) + ' as const;\n'); json.dump(out, open('video/rf6/timeline.json', 'w'), indent=1)
for s in segs: print(s['id'], 'at', round(s['at'], 2), 'end', round(s['end'], 2), 'speed', s['speed'])
print('total', round(TOTAL, 2), 'narration end', round(NA + START['n10'] + LEN['n10'], 2), 'blink at', round(NA + blinkT, 2))
