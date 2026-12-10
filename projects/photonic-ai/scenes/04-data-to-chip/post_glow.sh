#!/usr/bin/env bash
# Restrained bloom for Scene 4 (brief: no excessive bloom). usage: post_glow.sh INPUT OUTPUT [ffmpeg output args]
set -euo pipefail
IN="$1"; OUT="$2"; shift 2
ffmpeg -v error -y -i "$IN" -filter_complex "[0:v]format=gbrp,split=2[a][b];[b]curves=all='0/0 0.5/0 1/1',gblur=sigma=12[g];[a][g]blend=all_mode=screen:all_opacity=0.32,format=yuv420p[v]" -map "[v]" "$@" "$OUT"
