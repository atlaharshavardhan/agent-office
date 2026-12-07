#!/bin/bash
# iPhone Duo full clip (Remotion + three.js): open -> home -> Photos -> home -> close -> turn -> cover screen.
# Usage: ./render-movie.sh [stills|all]
set -e
cd "$(dirname "$0")"
B=/opt/pw-browsers/chromium_headless_shell-1243/chrome-headless-shell-linux64/chrome-headless-shell
O="--browser-executable=$B --gl=swangle --log=error"
mkdir -p out/movie
F="0 40 66 120 170 205 230 250 300 340"
for f in $F; do npx remotion still src/index.jsx DuoMovie out/movie/frame-$f.png --frame=$f $O; done
python3 -c "
from PIL import Image
n='$F'.split()
ims=[Image.open(f'out/movie/frame-{a}.png').convert('RGB').resize((270,480)) for a in n]
c=Image.new('RGB',(270*5,960));[c.paste(im,((i%5)*270,(i//5)*480)) for i,im in enumerate(ims)];c.save('out/movie/stages.jpg',quality=88)"
if [ "$1" = all ]; then
  npx remotion render src/index.jsx DuoMovie out/movie/duo-open-to-close.mp4 --codec=h264 --crf=16 $O
fi
ls out/movie
