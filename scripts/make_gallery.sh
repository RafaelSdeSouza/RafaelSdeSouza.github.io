#!/bin/sh
set -eu
cd "$(dirname "$0")"/..
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
python3 scripts/draw_depth.py "$work/depth.json" 2
for name in sagui radialpaths spectropath sconce
do
  OMP_NUM_THREADS=3 OPENBLAS_NUM_THREADS=2 blender -b -t 7 --python-exit-code 1 -P scripts/gallery.py -- "$name" "$work/$name.png" 2256 "$work/depth.json"
  convert "$work/$name.png" -strip -quality 91 "assets/images/observatory/$name.webp"
done
