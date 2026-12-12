#!/usr/bin/env bash
# Clip 3 (cat -> pixels -> RGB -> light -> chip) + alien "ethereal" narration, each sentence on its picture.
# Narration sped 1.12x (pitch kept); video sections slowed with motion interpolation to match.
#   "First, we break the image into tiny pixels."              -> pixels   0.00-2.25 s of clip
#   "Each pixel becomes numbers for red, green, and blue."     -> RGB      2.25-5.00 s
#   "These values travel as light into the photonic chip,"     -> beams    5.00-7.00 s
#   "where light pathways process the information."            -> chip     7.00-10.0 s
set -euo pipefail
CLIP="$1"; VO="$2"; OUT="$3"
T=1.12
# section: start end target_seconds
SEG=("0.00 2.25 3.57" "2.25 5.00 3.84" "5.00 7.00 3.30" "7.00 10.00 3.00")
fc=""; k=0
for s in "${SEG[@]}"; do set -- $s; a=$1; b=$2; d=$3
  f=$(python3 -c "print(round($d/($b-$a),4))")
  fc+="[0:v]trim=$a:$b,setpts=PTS-STARTPTS,setpts=$f*PTS,minterpolate=fps=30:mi_mode=mci:mc_mode=aobmc:vsbmc=1,trim=duration=$d,setpts=PTS-STARTPTS,scale=1080:1920:flags=lanczos,format=yuv420p[v$k];"
  fc+="[0:a]atrim=$a:$b,asetpts=PTS-STARTPTS,atempo=$(python3 -c "print(round(1/$f,4))"),apad,atrim=duration=$d[o$k];"
  k=$((k+1))
done
fc+="[v0][v1][v2][v3]concat=n=4:v=1:a=0,unsharp=5:5:0.4,tpad=stop_mode=clone:stop_duration=1,trim=duration=13.84[v];"
# background: the clip's own music/effects at near full level, dipping ~5 dB only while the alien speaks
fc+="[o0][o1][o2][o3]concat=n=4:v=0:a=1,volume=-2dB[amb];"
fc+="[1:a]atempo=$T,adelay=150|150,apad=whole_dur=13.84,asplit=2[vo][sc];"
fc+="[amb][sc]sidechaincompress=threshold=0.03:ratio=3:attack=40:release=350[duck];"
fc+="[duck][vo]amix=inputs=2:normalize=0:duration=longest,alimiter=limit=0.8,afade=t=out:st=13.4:d=0.4[a]"
ffmpeg -v error -y -i "$CLIP" -i "$VO" -filter_complex "$fc" -map "[v]" -map "[a]" -t 13.86 -r 30 \
  -c:v libx264 -crf 18 -preset slow -c:a aac -b:a 192k -ar 48000 -movflags +faststart "$OUT"
