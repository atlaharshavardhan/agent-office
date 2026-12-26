#!/bin/bash
# v2: shuttle drifting across the top; astronaut drops out of it and falls slowly into the hole.
# Usage: compose_v2.sh ASTRO_SEQ_DIR SHUTTLE.png OUT.mp4 [extra ffmpeg output args, e.g. -ss 6 -frames:v 1]
D=/tmp/claude-0/s/516252840724/scratchpad/drive
DUR=13.1667
P="min(t/$DUR,1)"
E="pow($P,1.25)"                                                # slow start, steady fall
S="(0.5*pow(0.38,$E))"                                          # astronaut size 0.5 -> 0.19
SX="(300+330*$P)"                                               # shuttle centre x: drifts left -> right
SY="(250+10*sin(t*0.7))"                                        # gentle bob
BG="[0:v]scale=1728:972,crop=1080:972:0:0,format=rgba[band];[2:v]format=gray[m];[band][m]alphamerge[bandA];[1:v][bandA]overlay=0:474[bg]"
AST="[3:v]format=rgba,scale=w='trunc(640*$S/2)*2':h='trunc(640*$S/2)*2':eval=frame[ast]"
SH="[4:v]format=rgba,scale=620:620[sh]"
OV="[bg][ast]overlay=x='325+275*$E-overlay_w/2':y='355+635*$E-overlay_h/2':eval=frame[b2];[b2][sh]overlay=x='$SX-310':y='$SY-310':eval=frame,format=yuv420p[out]"
out="$3"; shift 3
ffmpeg -y -loglevel error -i $D/clean1080.mp4 -loop 1 -framerate 24 -i $D/stars.png -loop 1 -framerate 24 -i $D/mask.png -framerate 24 -start_number 1 -i "$ASTRO/a_%04d.png" -loop 1 -framerate 24 -i "$SHUTTLE" \
  -filter_complex "$BG;$AST;$SH;$OV" -map "[out]" -r 24 -t $DUR "$@" "$out"
