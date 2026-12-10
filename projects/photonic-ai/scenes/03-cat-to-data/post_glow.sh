#!/usr/bin/env bash
# Soft bloom on bright areas (tiles, scan line). Works on a still or a video.
# usage: post_glow.sh INPUT OUTPUT [extra ffmpeg output args]
set -euo pipefail
IN="$1"; OUT="$2"; shift 2
ffmpeg -v error -y -i "$IN" -filter_complex "\
[0:v]format=gbrp,split=3[a][b][c];\
[b]curves=all='0/0 0.45/0 1/1',gblur=sigma=14[g1];\
[c]curves=all='0/0 0.30/0 1/1',gblur=sigma=42[g2];\
[a][g1]blend=all_mode=screen:all_opacity=0.50[t];\
[t][g2]blend=all_mode=screen:all_opacity=0.35,format=yuv420p[v]" -map "[v]" "$@" "$OUT"
