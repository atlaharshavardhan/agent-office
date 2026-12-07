#!/bin/bash
# iPhone Duo simple close clip: both hands close it, then it turns right to the cover screen.
# Usage: ./render-close.sh [stills|all]
set -e
cd "$(dirname "$0")"
B=/opt/pw-browsers/chromium_headless_shell-1243/chrome-headless-shell-linux64/chrome-headless-shell
mkdir -p out/close
F="0 30 45 55 65 75 85 119"
for f in $F; do
  npx remotion still src/index.jsx DuoCloseStill out/close/frame-$f.png --props="{\"frame\":$f}" --browser-executable=$B --log=error
done
python3 -c "
from PIL import Image
n='$F'.split()
ims=[Image.open(f'out/close/frame-{a}.png').convert('RGB').resize((324,576)) for a in n]
c=Image.new('RGB',(324*len(ims),576));[c.paste(im,(i*324,0)) for i,im in enumerate(ims)];c.save('out/close/stages.jpg',quality=88)"
if [ "$1" = all ]; then
  npx remotion render src/index.jsx DuoClose out/close/duo-close.mp4 --codec=h264 --crf=16 --browser-executable=$B --log=error
  npx remotion render src/index.jsx DuoOpen out/close/duo-open.mp4 --codec=h264 --crf=16 --browser-executable=$B --log=error
fi
ls out/close
