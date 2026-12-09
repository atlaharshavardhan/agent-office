#!/usr/bin/env bash
# Assemble Scene 2 (6.0 s, 1080x1920, 30 fps, silent):
#   0-2 s  Part A  existing hook footage: photonic chip, laser travelling (hook 5.0-7.0 s)
#   2-4 s  Part B  Blender research-paper insert (render/frames, 60 frames, RGBA on #030407)
#   4-6 s  Part C  existing chip footage, slow push toward the optical pathways
# Transitions: A->B 8-frame dissolve through soft blur, B->C 10-frame dissolve with push.
set -euo pipefail
cd "$(dirname "$0")"
HOOK=../01-photonic-chip/video/hook_7s_1080x1920_30fps.mp4
OUT=render/scene2_6s_1080x1920_30fps.mp4
T=render/tmp; mkdir -p "$T"

# Part A: last 2 s of the hook (chip + laser), held 10 extra frames under the dissolve
ffmpeg -v error -y -ss 5.0 -i "$HOOK" -t 2.0 -vf "tpad=stop_mode=clone:stop_duration=0.34" -an -c:v libx264 -crf 12 -pix_fmt yuv420p "$T/a.mp4"

# Part B: RGBA frames over #030407
ffmpeg -v error -y -f lavfi -i "color=0x030407:s=1080x1920:r=30:d=3" -framerate 30 -i render/frames/frame_%04d.png \
  -filter_complex "[0][1]overlay=format=auto:eof_action=repeat,tpad=stop_mode=clone:stop_duration=0.3,format=yuv420p" -frames:v 69 -c:v libx264 -crf 12 "$T/b.mp4"

# Part C: hook 4.6-7.0 s (laser entering and splitting) with a slow push toward the waveguides
ffmpeg -v error -y -ss 4.6 -i "$HOOK" -t 2.34 -vf "scale=1080*4:-1,zoompan=z='1+0.32*(on/70)*(on/70)*(3-2*on/70)/1':x='iw*0.53-iw/zoom/2':y='ih*0.45-ih/zoom/2':d=1:s=1080x1920:fps=30" -frames:v 70 -an -c:v libx264 -crf 12 -pix_fmt yuv420p "$T/c.mp4"

# join: A (2 s) xfade B at 1.73 s (8 frames), then B xfade C so C's push starts under the dissolve
ffmpeg -v error -y -i "$T/a.mp4" -i "$T/b.mp4" -i "$T/c.mp4" -filter_complex "\
[0]settb=1/30,setpts=PTS-STARTPTS[a];[1]settb=1/30,setpts=PTS-STARTPTS[b];[2]settb=1/30,setpts=PTS-STARTPTS[c];\
[a][b]xfade=transition=fadeblack:duration=0.27:offset=1.87[ab];\
[ab][c]xfade=transition=zoomin:duration=0.33:offset=3.80,trim=duration=6,format=yuv420p[v]" \
  -map "[v]" -an -r 30 -c:v libx264 -crf 16 -preset slow -movflags +faststart "$OUT"
ffprobe -v error -show_entries format=duration -of csv=p=0 "$OUT"

# Hook + Scene 2 combined (11 s): full 7 s hook (ends on the photonic chip, so it replaces Part A),
# dissolve into the paper insert at 7 s, then the push back into the chip.
OUT2=render/hook_plus_scene2_11s_1080x1920_30fps.mp4
ffmpeg -v error -y -i "$HOOK" -i "$T/b.mp4" -i "$T/c.mp4" -filter_complex "\
[0]settb=1/30,setpts=PTS-STARTPTS,tpad=stop_mode=clone:stop_duration=0.14[a];[1]settb=1/30,setpts=PTS-STARTPTS[b];[2]settb=1/30,setpts=PTS-STARTPTS[c];\
[a][b]xfade=transition=fadeblack:duration=0.27:offset=6.87[ab];\
[ab][c]xfade=transition=zoomin:duration=0.33:offset=8.80,trim=duration=11,format=yuv420p[v]" \
  -map "[v]" -an -r 30 -c:v libx264 -crf 16 -preset slow -movflags +faststart "$OUT2"
ffprobe -v error -show_entries format=duration -of csv=p=0 "$OUT2"
