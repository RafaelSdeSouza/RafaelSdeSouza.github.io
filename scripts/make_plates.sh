#!/bin/sh
set -eu
cd "$(dirname "$0")"/..
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
for n in 2 1
do
  python3 scripts/draw_depth.py "$work/geo.json" "$n"
  blender -b -t 7 --python-exit-code 1 -P scripts/render_depth.py -- "$work/geo.json" "$work/plate.png" 1680 56
  convert "$work/plate.png" -strip -quality 92 "assets/images/observatory/radial-depth-$n.webp"
done
