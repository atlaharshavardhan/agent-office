#!/bin/bash
# Renders the iPhone Duo fold clips (Remotion, 2D Figma art) into out/fold/.
# Usage: ./render-fold.sh [stills|all]
set -e
cd "$(dirname "$0")"
B=/opt/pw-browsers/chromium_headless_shell-1243/chrome-headless-shell-linux64/chrome-headless-shell
mkdir -p out/fold
for a in 0 45 90 135 180; do
  npx remotion still src/index.jsx DuoFoldStill out/fold/stage-$a.png --props="{\"angle\":$a}" --browser-executable=$B --log=error
done
npx remotion still src/index.jsx DuoFoldStill out/fold/stage-closed-centred.png --props='{"angle":180,"centred":1}' --browser-executable=$B --log=error
for t in 60 90 120 180; do
  npx remotion still src/index.jsx DuoFoldStill out/fold/stage-turn-$t.png --props="{\"turn\":$t}" --browser-executable=$B --log=error
done
mv out/fold/stage-turn-180.png out/fold/stage-cover-screen.png
python3 -c "
from PIL import Image
n=['0','45','90','135','180','closed-centred','turn-60','turn-90','turn-120','cover-screen']
ims=[Image.open(f'out/fold/stage-{a}.png').convert('RGB').resize((360,640)) for a in n]
c=Image.new('RGB',(360*len(ims),640));[c.paste(im,(i*360,0)) for i,im in enumerate(ims)];c.save('out/fold/stages.jpg',quality=88)"
if [ "$1" = all ]; then
  npx remotion render src/index.jsx DuoFold out/fold/duo-fold.mp4 --codec=h264 --crf=16 --browser-executable=$B --log=error
  npx remotion render src/index.jsx DuoUnfold out/fold/duo-unfold.mp4 --codec=h264 --crf=16 --browser-executable=$B --log=error
fi
ls out/fold
