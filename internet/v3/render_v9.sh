#!/bin/bash
# FINAL Part 2 render (all locked design). Usage: ./render_final.sh LANE   (A, B or C). 30-frame pieces, one worker, glitch check + retry; re-running skips finished pieces.
cd "$(dirname "$0")"; C=../video/rf6; mkdir -p $C
job() { ID=$1; A=$2; B=$3; OUT=$4; : > $C/$OUT.txt
  for a in $(seq $A 30 $B); do b=$((a+29)); [ $b -gt $B ] && b=$B; g=$C/$OUT-$a.mp4; echo "file '$OUT-$a.mp4'" >> $C/$OUT.txt; [ -f "$g" ] && continue
    for try in 1 2 3 4; do
      npx remotion render bundleY $ID $C/tmp-$OUT-$a.mp4 --frames=$a-$b --muted --codec=h264 --crf=16 --concurrency=1 --gl=swangle --timeout=300000 > /dev/null 2>&1
      [ -f $C/tmp-$OUT-$a.mp4 ] || continue
      python3 check_glitch.py $C/tmp-$OUT-$a.mp4 | grep -q "glitch_frames=0 " && break; echo "glitch in $OUT $a, try $try"; rm -f $C/tmp-$OUT-$a.mp4; done
    [ -f $C/tmp-$OUT-$a.mp4 ] && mv $C/tmp-$OUT-$a.mp4 "$g" && echo "ok $OUT $a" || { echo "FAILED $OUT $a"; exit 1; }; done
  rm -f $C/$OUT.mp4; ffmpeg -v error -y -f concat -safe 0 -i $C/$OUT.txt -c copy $C/$OUT.mp4; echo "DONE $OUT"; }
case $1 in
 A) job ArriveRealV 0 399 arn;;
 B) job GlobeCutV 0 329 gcn; job HookFlashV 0 20 hf;;
 C) job PhotoShatterV 0 119 pbn; job RefBinWallV 0 119 bw; job S1V 4 105 s1n;;
 D) job SeaCableFastV 0 149 cbf; job RefShoreV 0 149 shn; job HookTravelFastV 0 104 gtf;;
esac
echo ALLDONE $1
