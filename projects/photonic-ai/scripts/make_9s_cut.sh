#!/usr/bin/env bash
# Scene 1 + Scene 2 narrated cut (9.0 s): hook 0-7 s, dissolve into the Blender paper insert 7-9 s,
# Kokoro am_michael narration (peaks -4 dBFS). Output: final/scene1_2_narrated_9s_1080x1920_30fps.mp4
set -euo pipefail
cd "$(dirname "$0")/.."
HOOK=scenes/01-photonic-chip/video/hook_7s_1080x1920_30fps.mp4
FR=scenes/02-research-paper/render/frames
VO=assets/audio/narration/narration_9s_am_michael.wav
OUT=final/scene1_2_narrated_9s_1080x1920_30fps.mp4
mkdir -p final
ffmpeg -v error -y -i "$HOOK" -f lavfi -i "color=0x030407:s=1080x1920:r=30:d=3" -framerate 30 -i "$FR/frame_%04d.png" -i "$VO" -filter_complex "\
[1][2]overlay=format=auto:eof_action=repeat,trim=end_frame=69,settb=1/30,setpts=PTS-STARTPTS[b];\
[0]settb=1/30,setpts=PTS-STARTPTS,tpad=stop_mode=clone:stop_duration=0.14[a];\
[a][b]xfade=transition=fadeblack:duration=0.27:offset=6.87,trim=duration=9,format=yuv420p[v]" \
  -map "[v]" -map 3:a -c:v libx264 -crf 16 -preset slow -r 30 -c:a aac -b:a 192k -ar 48000 -t 9 -movflags +faststart "$OUT"
ffprobe -v error -show_entries format=duration:stream=codec_name,width,height,r_frame_rate -of compact "$OUT"
