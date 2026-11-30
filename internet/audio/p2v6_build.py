"""Part 2 v6: assemble the video with ffmpeg from the same timeline the Remotion preview uses (no Remotion video decoding, so no rolled frames).
Usage: python audio/p2v6_build.py <out.mp4> [scale 0-1, default 1] [crf, default 17]"""
import json, subprocess, sys, os
out = sys.argv[1]; SC = float(sys.argv[2]) if len(sys.argv) > 2 else 1.0; CRF = sys.argv[3] if len(sys.argv) > 3 else '17'
T = json.load(open('video/rf6/timeline.json')); NA, FADE, FPS = T['NA'], T['FADE'], 30
W, H = int(round(1080 * SC / 2) * 2), int(round(1920 * SC / 2) * 2)
tmp = 'video/rf6/seg'; os.makedirs(tmp, exist_ok=True)
# 1. merge the two 'ar' pieces (speed change inside one scene, no dissolve between them)
segs = []; i = 0; S = T['SEG']
while i < len(S):   # 29 Nov: parts of the same clip (same group) are joined into ONE scene: no dissolve between them, so nothing shows twice
    j = i
    while j + 1 < len(S) and S[j + 1]['group'] == S[i]['group']: j += 1
    parts = S[i:j + 1]; segs.append(dict(id=parts[0]['group'] if len(parts) > 1 else parts[0]['id'], parts=parts, at=parts[0]['at'], end=parts[-1]['end'], fade=True if len(parts) > 1 else parts[0]['fade'])); i = j + 1

# camera moves per scene part: (zoom start, zoom end, focus-x start, end, focus-y start, end); 0.5 = centre. Smooth ease over the part.
CAM = {'s1': (1.08, 1.0, .5, .5, .5, .5), 'b2': (1.2, 1.0, .5, .5, .45, .5), 's5': (1.0, 1.14, .5, .5, .5, .45), 's6': (1.14, 1.0, .6, .45, .5, .5),
 'pb': (1.0, 1.06, .5, .5, .5, .5), 'pa': (1.0, 1.0, .5, .5, .5, .5), 'tw1': (1.22, 1.22, .5, .5, .9, .1), 'ug': (1.12, 1.12, .25, .75, .5, .5),
 'rt': (1.0, 1.1, .5, .5, .5, .5), 'sh': (1.0, 1.06, .5, .55, .5, .5), 'cb1': (1.0, 1.06, .5, .5, .5, .5), 'cb2': (1.06, 1.12, .5, .5, .5, .5), 'bw1': (1.0, 1.0, .5, .5, .5, .5), 'bw2': (1.0, 1.05, .5, .5, .5, .55), 'sbb': (1.12, 1.12, .62, .38, .5, .5),
 'rp': (1.0, 1.16, .5, .45, .5, .5), 'gc1': (1.0, 1.14, .5, .58, .5, .62), 'gc2': (1.14, 1.0, .58, .5, .62, .5), 'tw': (1.22, 1.22, .5, .5, .85, .1),
 'nt': (1.0, 1.2, .5, .5, .5, .5), 'ar1': (1.0, 1.06, .5, .5, .5, .5), 'ar2': (1.06, 1.2, 540, 540, 880, 868, 'pt'), 'en': (1.0, 1.08, .5, .5, .5, .5)}
def camf(pid, pd):
    c = CAM.get(pid, (1, 1, .5, .5, .5, .5)); z0, z1, a0, a1, b0, b1 = c[:6]; e = f"(st(0,min(1,t/{pd:.3f}));ld(0)*ld(0)*(3-2*ld(0)))"
    Z = f"({z0}+({z1}-{z0})*{e})"
    if len(c) > 6:   # focus POINT in the 1080x1920 picture: the camera keeps that point in the middle of the frame while it zooms
        px = f"({a0}+({a1}-{a0})*{e})*{SC}"; py = f"({b0}+({b1}-{b0})*{e})*{SC}"
        return f"scale=w='trunc({W}*{Z}/2)*2':h='trunc({H}*{Z}/2)*2':eval=frame,crop={W}:{H}:'max(0,min(iw-{W},({px})*{Z}-{W}/2))':'max(0,min(ih-{H},({py})*{Z}-{H}/2))',"
    FX = f"({a0}+({a1}-{a0})*{e})"; FY = f"({b0}+({b1}-{b0})*{e})"
    return f"scale=w='trunc({W}*{Z}/2)*2':h='trunc({H}*{Z}/2)*2':eval=frame,crop={W}:{H}:'(iw-{W})*{FX}':'(ih-{H})*{FY}',"
# 2. cut each scene to its exact length (sped up or slowed down) as its own small file
files = []
for k, g in enumerate(segs):
    nxt = segs[k + 1]['at'] if k + 1 < len(segs) else g['end']
    dur = nxt - g['at'] + (FADE if k + 1 < len(segs) else 0); nfr = round(dur * FPS)
    ins = []; fc = ''; labels = ''
    for q, p in enumerate(g['parts']):
        ins += ['-i', f"video/{p['folder']}/{os.path.basename(p['file'])}"]
        fc += f"[{q}:v]trim=start={p['a'] - p['off']:.4f}:end={p['b'] - p['off'] + 0.5:.4f},setpts=(PTS-STARTPTS)/{p['speed']:.5f},fps={FPS},"
        pd = (p['end'] - p['at'])
        fc += f"scale={W}:{H}," + camf(p['id'], pd if len(g['parts']) > 1 else dur)
        fc += f"trim=end={pd:.4f}[v{q}];" if len(g['parts']) > 1 else f"tpad=stop_mode=clone:stop_duration=2,trim=end={dur:.4f},setpts=PTS-STARTPTS[v{q}];"
        labels += f'[v{q}]'
    if len(g['parts']) > 1: fc += f"{labels}concat=n={len(g['parts'])}:v=1:a=0,tpad=stop_mode=clone:stop_duration=2,trim=end={dur:.4f},setpts=PTS-STARTPTS[o];"
    else: fc = fc.replace('[v0]', '[o]')
    fc += f'[o]scale={W}:{H},format=yuv420p[z]'
    f = f"{tmp}/{k:02d}-{g['id']}.mp4"
    r = subprocess.run(['ffmpeg', '-v', 'error', '-y'] + ins + ['-filter_complex', fc, '-map', '[z]', '-frames:v', str(nfr), '-c:v', 'libx264', '-crf', '15', '-preset', 'fast', '-r', str(FPS), f], capture_output=True, text=True)
    if r.returncode: print('FAIL', g['id'], r.stderr[-400:]); sys.exit(1)
    files.append((f, g))
# 3. hook + scenes, 0.12 s dissolves, watermark, sound
ins = ['-i', 'video/internet-part2-hook-v13.mp4'] + sum([['-i', f] for f, g in files], []) + ['-i', 'video/part2v1/mark.png', '-i', 'video/rf6/caps.mov', '-i', 'v3/public/p2v6/audio.wav']
n = len(files); fc = f'[0:v]scale={W}:{H},format=yuv420p[h];'; prev = '[h]'
for k, (f, g) in enumerate(files):
    fc += f"{prev}[{k + 1}:v]xfade=transition=fade:duration={FADE}:offset={NA + g['at']:.3f}[x{k}];"; prev = f'[x{k}]'
fc += f"[{n + 2}:v]scale={W}:{H},format=rgba[cp];{prev}[cp]overlay=0:0:format=auto[cv];[{n + 1}:v]format=rgba,colorchannelmixer=aa=0.3,scale={int(420 * SC)}:-1[wm];[cv][wm]overlay={int(24 * SC)}:{int(926 * SC)}:enable='between(t,{NA},{NA + [x for x in T['SEG'] if x['id'] == 'en'][0]['at'] + 0.05:.3f})'[v];"
fc += f"[0:a]apad[ha];[ha][{n + 3}:a]amix=inputs=2:normalize=0:duration=longest,alimiter=limit=0.94[a]"
cmd = ['ffmpeg', '-v', 'error', '-y'] + ins + ['-filter_complex', fc, '-map', '[v]', '-map', '[a]', '-t', f"{T['TOTAL']:.3f}", '-c:v', 'libx264', '-crf', CRF, '-preset', 'medium', '-pix_fmt', 'yuv420p', '-r', str(FPS), '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', out]
r = subprocess.run(cmd, capture_output=True, text=True); print('final', r.returncode, r.stderr[-500:])
