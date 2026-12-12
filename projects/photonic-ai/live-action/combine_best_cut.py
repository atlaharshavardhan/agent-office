"""Best-cut assembly of the 8 live-action photonic-chip clips (man + alien story).
Keeps one continuous story, removes repeated beats, upscales to 1080x1920 @ 30 fps, evens out loudness.

Usage: python3 combine_best_cut.py CLIPS_DIR OUT.mp4
CLIPS_DIR holds v1.mp4 .. v8.mp4 in upload order, plus v9.mp4 = transition_chip_to_room_with_voice.mp4:
  v1 lab intro -> chip        v2 cat appears, scan         v3 cat -> pixels -> RGB -> beams -> chip
  v4 RGB values explained     v5 (repeat of v4, dropped)    v6 into the chip waveguides
  v7 photonic chip + 1+1=2    v8 the complete flow -> AI result: cat
"""
import subprocess, sys

CLIPS, OUT = sys.argv[1], sys.argv[2]
# (clip, start, end, transition INTO this segment in seconds)
EDL = [
    (1, 0.00, 10.04, 0.0),    # lab (kept in full): man + alien, push in to the photonic chip
    (9, 0.00, 3.85, 0.20),    # transition: chip -> pull back -> alien: "Let me show you how it works" (v9 = transition_chip_to_room_with_voice.mp4)
    (2, 0.20, 10.00, 0.15),   # alien summons the cat, laser scan
    (10, 0.00, 13.80, 0.12),  # cat -> pixels -> RGB -> beams -> chip, with the ethereal alien narration (v10 = clip3_with_alien_narration.mp4)
    (4, 0.30, 10.00, 0.15),   # reaction, RGB values as light intensity, merge into one pixel colour
    # v5 dropped: repeats v4's RGB panel and has stray text on screen
    (6, 3.20, 8.30, 0.30),    # inside the chip: light racing through waveguides (v6 0-3.2 repeats v3's end)
    (7, 8.30, 12.00, 0.30),   # two light waves meet: interference, 1 + 1 = 2 (v7 0-8.3 repeats v6)
    (8, 0.00, 16.04, 0.30),   # "The Complete Flow" -> photonic calculation -> electronic processing -> AI result: Cat (kept in full)
]
cmd = ["ffmpeg", "-v", "error", "-y"]
fc = []
for k, (c, a, b, _) in enumerate(EDL):
    cmd += ["-i", f"{CLIPS}/v{c}.mp4"]
    fc.append(f"[{k}:v]trim={a}:{b},setpts=PTS-STARTPTS,scale=1080:1920:flags=lanczos,fps=30,format=yuv420p,settb=1/30[v{k}]")
    fc.append(f"[{k}:a]atrim={a}:{b},asetpts=PTS-STARTPTS,loudnorm=I=-16:TP=-1.5:LRA=11,aresample=48000,aformat=channel_layouts=stereo[a{k}]")
pv, pa, t = "v0", "a0", EDL[0][2] - EDL[0][1]
for k in range(1, len(EDL)):
    c, a, b, x = EDL[k]
    fc.append(f"[{pv}][v{k}]xfade=transition=fade:duration={x}:offset={t - x:.3f}[xv{k}]")
    fc.append(f"[{pa}][a{k}]acrossfade=d={x}:c1=tri:c2=tri[xa{k}]")
    pv, pa, t = f"xv{k}", f"xa{k}", t - x + (b - a)
fc.append(f"[{pv}]unsharp=5:5:0.5[vout]")
fc.append(f"[{pa}]afade=t=in:d=0.15,afade=t=out:st={t - 0.5:.3f}:d=0.5[aout]")
cmd += ["-filter_complex", ";".join(fc), "-map", "[vout]", "-map", "[aout]", "-r", "30",
        "-c:v", "libx264", "-crf", "21", "-preset", "slow", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", OUT]
subprocess.run(cmd, check=True)
print(f"expected length {t:.2f}s")
