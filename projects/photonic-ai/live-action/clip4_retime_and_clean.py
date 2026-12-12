"""Clip 4: remove the gibberish side panel, slow the alien's explanation and add breathing pauses between her sentences."""
import subprocess, sys
SRC, OUT = sys.argv[1], sys.argv[2]
# (start, end, speed): man's line untouched; alien phrases at 0.88x; the gaps between her sentences stretched into pauses
SEG = [(0.00, 2.86, 1.0),
       (2.86, 4.31, 0.88), (4.31, 4.40, 0.20),
       (4.40, 5.61, 0.88), (5.61, 5.70, 0.20),
       (5.70, 7.52, 0.88), (7.52, 7.70, 0.36),
       (7.70, 10.04, 0.88)]
clean = ("delogo=x=530:y=498:w=188:h=296:enable='between(t,4.25,7.0)',"
         "delogo=x=590:y=440:w=128:h=362:enable='between(t,7.0,7.7)',"
         "delogo=x=640:y=380:w=78:h=442:enable='between(t,7.7,8.4)',split=4[c0][c1][c2][c3];"
         "[c1]crop=188:296:530:498,gblur=sigma=16[p1];[c2]crop=128:362:590:440,gblur=sigma=16[p2];[c3]crop=78:442:640:380,gblur=sigma=16[p3];"
         "[c0][p1]overlay=530:498:enable='between(t,4.25,7.0)'[d1];[d1][p2]overlay=590:440:enable='between(t,7.0,7.7)'[d2];"
         "[d2][p3]overlay=640:380:enable='between(t,7.7,8.4)',split=%d" % len(SEG))
fc = "[0:v]" + clean + "".join(f"[s{k}]" for k in range(len(SEG))) + ";"
fc += "[0:a]asplit=%d" % len(SEG) + "".join(f"[t{k}]" for k in range(len(SEG))) + ";"
total = 0
for k, (a, b, sp) in enumerate(SEG):
    fc += f"[s{k}]trim={a}:{b},setpts=(PTS-STARTPTS)/{sp}[v{k}];"
    at = []; r = sp
    while r < 0.5:
        at.append("atempo=0.5"); r /= 0.5
    at.append(f"atempo={r:.4f}")
    fc += f"[t{k}]atrim={a}:{b},asetpts=PTS-STARTPTS,{','.join(at)},apad,atrim=duration={(b - a) / sp:.4f}[a{k}];"
    total += (b - a) / sp
n = len(SEG)
fc += "".join(f"[v{k}]" for k in range(n)) + f"concat=n={n}:v=1:a=0,minterpolate=fps=30:mi_mode=mci:mc_mode=aobmc:vsbmc=1,scale=1080:1920:flags=lanczos,unsharp=5:5:0.4,format=yuv420p[v];"
fc += "".join(f"[a{k}]" for k in range(n)) + f"concat=n={n}:v=0:a=1,aresample=48000[a]"
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", SRC, "-filter_complex", fc, "-map", "[v]", "-map", "[a]", "-r", "30", "-t", f"{total:.2f}",
                "-c:v", "libx264", "-crf", "18", "-preset", "slow", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", OUT], check=True)
print(f"length {total:.2f}s")
