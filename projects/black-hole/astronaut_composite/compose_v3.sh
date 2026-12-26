#!/bin/bash
# v3: shuttle flies all the way across the top (left -> right) with a flickering engine flame;
# the astronaut drops out mid-pass and falls slowly into the hole.
# Usage: ASTRO=seq_dir SHUTTLE=shuttle.png FLAME=flame.png ./compose_v3.sh OUT [extra ffmpeg output args]
D=/tmp/claude-0/s/516252840724/scratchpad/drive
DUR=13.1667
T0=4.0                                                           # drop time (s)
P="min(t/$DUR,1)"
Q="clip((t-$T0)/($DUR-$T0),0,1)"
E="pow($Q,1.25)"                                                 # fall progress after the drop
S="(0.5*pow(0.38,$E))"                                           # astronaut size 0.5 -> 0.19
SX="(-240+1560*$P)"                                              # shuttle centre x: crosses the whole frame
SY="(250+10*sin(t*0.7))"                                         # gentle bob
X0=268.9                                                         # astronaut x at the drop (under the shuttle)
FL="(1+0.14*sin(t*41)+0.09*sin(t*27+1)+0.06*sin(t*67+2))"        # flame flicker
BG="[0:v]scale=1728:972,crop=1080:972:0:0,format=rgba[band];[2:v]format=gray[m];[band][m]alphamerge[bandA];[1:v][bandA]overlay=0:474[bg]"
AST="[3:v]format=rgba,scale=w='trunc(640*$S/2)*2':h='trunc(640*$S/2)*2':eval=frame[ast]"
SH="[4:v]format=rgba,scale=620:620[sh]"
FLM="[5:v]format=rgba,scale=w='trunc(400*$FL/2)*2':h='trunc(400*$FL/2)*2':eval=frame[fl]"
OV="[bg][ast]overlay=x='$X0+(565-$X0)*$E-overlay_w/2':y='355+635*$E-overlay_h/2':eval=frame:enable='gte(t,$T0)'[b2];[b2][fl]overlay=x='$SX-127-overlay_w/2':y='$SY-8-overlay_h/2':eval=frame[b3];[b3][sh]overlay=x='$SX-310':y='$SY-310':eval=frame,format=yuv420p[out]"
out="$1"; shift
ffmpeg -y -loglevel error -i $D/clean1080.mp4 -loop 1 -framerate 24 -i $D/stars.png -loop 1 -framerate 24 -i $D/mask.png -framerate 24 -start_number 1 -i "$ASTRO/a_%04d.png" \
  -loop 1 -framerate 24 -i "$SHUTTLE" -loop 1 -framerate 24 -i "$FLAME" \
  -filter_complex "$BG;$AST;$SH;$FLM;$OV" -map "[out]" -r 24 -t $DUR "$@" "$out"
