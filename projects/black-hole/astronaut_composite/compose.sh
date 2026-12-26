#!/bin/bash
# Usage: compose.sh still T ASTRO_PNG OUT.png   |   compose.sh video ASTRO_SEQ_DIR OUT.mp4
# Inputs in $D: clean1080.mp4 (station removed), stars.png (1080x1920 star canvas), mask.png (band feather)
D=/tmp/claude-0/s/516252840724/scratchpad/drive
DUR=13.1667
E="(min(t/$DUR,1)*min(t/$DUR,1)*(3-2*min(t/$DUR,1)))"          # ease in-out 0..1
S="(0.82*pow(0.2,$E))"                                         # astronaut size: shrinks as he falls away
BG="[0:v]scale=1728:972,crop=1080:972:0:0,format=rgba[band];[2:v]format=gray[m];[band][m]alphamerge[bandA];[1:v][bandA]overlay=0:474[bg]"
AST="[3:v]format=rgba,scale=w='trunc(640*$S/2)*2':h='trunc(640*$S/2)*2':eval=frame[ast]"
OV="[bg][ast]overlay=x='860-260*$E-overlay_w/2':y='1250-265*$E-overlay_h/2':eval=frame,format=yuv420p[out]"
if [ "$1" = still ]; then
  ffmpeg -y -loglevel error -ss $2 -i $D/clean1080.mp4 -loop 1 -i $D/stars.png -loop 1 -i $D/mask.png -loop 1 -itsoffset 0 -i "$3" \
    -filter_complex "[0:v]setpts=PTS+$2/TB[v0];${BG/\[0:v\]/[v0]};${AST/\[3:v\]/[3:v]setpts=PTS+$2\/TB,};$OV" -map "[out]" -ss $2 -frames:v 1 "$4"
else
  ffmpeg -y -loglevel error -i $D/clean1080.mp4 -loop 1 -framerate 24 -i $D/stars.png -loop 1 -framerate 24 -i $D/mask.png -framerate 24 -start_number 1 -i "$2/a_%04d.png" \
    -filter_complex "$BG;$AST;$OV" -map "[out]" -r 24 -t $DUR -c:v libx264 -crf 15 -preset slow "$3"
fi
