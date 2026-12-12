#!/usr/bin/env bash
# Clip 3 kept at original speed (10.0 s) with its own background sound, plus the ethereal alien voice, trimmed to fit:
#   0.15 s  "We break the image into tiny pixels."                  (pixels)
#   ~2.9 s  "Each pixel becomes numbers for red, green, and blue."   (RGB panel)
#   ~6.8 s  "These values travel as light into the photonic chip."   (beams -> chip)
# Dropped to fit 10 s: "First," and "where light pathways process the information."
set -euo pipefail
CLIP="$1"; VO="$2"; OUT="$3"
ffmpeg -v error -y -i "$CLIP" -i "$VO" -filter_complex "\
[1:a]aresample=48000,asplit=3[x1][x2][x3];\
[x1]atrim=1.03:3.78,asetpts=PTS-STARTPTS,afade=t=in:d=0.04,afade=t=out:st=2.6:d=0.15[p1];\
[x2]atrim=4.06:8.12,asetpts=PTS-STARTPTS,afade=t=in:d=0.04,afade=t=out:st=3.91:d=0.15[p2];\
[x3]atrim=8.51:11.80,asetpts=PTS-STARTPTS,afade=t=in:d=0.04,afade=t=out:st=3.14:d=0.15[p3];\
aevalsrc=0:d=0.15:s=48000:c=stereo[g0];aevalsrc=0:d=0.10:s=48000:c=stereo[g1];aevalsrc=0:d=0.05:s=48000:c=stereo[g2];\
[g0][p1][g1][p2][g2][p3]concat=n=6:v=0:a=1,atempo=1.04,apad=whole_dur=10,atrim=duration=10,asplit=2[vo][sc];\
[0:a]aresample=48000,volume=-2dB[bg];\
[bg][sc]sidechaincompress=threshold=0.03:ratio=3:attack=40:release=350[duck];\
[duck][vo]amix=inputs=2:normalize=0:duration=first,alimiter=limit=0.8,afade=t=out:st=9.7:d=0.3[a];\
[0:v]scale=1080:1920:flags=lanczos,fps=30,unsharp=5:5:0.4,format=yuv420p,tpad=stop_mode=clone:stop_duration=0.2,trim=duration=10[v]" \
  -map "[v]" -map "[a]" -t 10 -c:v libx264 -crf 18 -preset slow -c:a aac -b:a 192k -ar 48000 -movflags +faststart "$OUT"
