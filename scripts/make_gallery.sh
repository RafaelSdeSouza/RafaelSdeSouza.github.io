#!/bin/sh
# Offline rerun: GALLERY_INPUTS=/path/with/both/inputs sh scripts/make_gallery.sh
set -eu
cd "$(dirname "$0")"/..
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
inputs=${GALLERY_INPUTS:-$work}
if [ "$inputs" = "$work" ]; then
  curl -fsSL --retry 2 'https://raw.githubusercontent.com/COINtoolbox/crp8_segmentation/9c4b884a2bc9759b68fa90cc813286b401184960/data/raw/datacube_sagui-8.fits' -o "$inputs/sagui8.fits"
  curl -fsSL --retry 2 'https://raw.githubusercontent.com/COINtoolbox/NB_GCs/e4d0b6cc8df371ed3a7b6e90c132de4c83d24364/Dataset/GCs_full.csv' -o "$inputs/GCs_full.csv"
fi
for name in sagui counts capivara sconce radialpaths spectropath forest
do
  OMP_NUM_THREADS=3 OPENBLAS_NUM_THREADS=1 blender -b -t 7 --python-exit-code 1 -P scripts/gallery.py -- "$name" "$work/$name.png" 2256 "$inputs"
  convert "$work/$name.png" -strip -quality 91 "$work/$name.webp"
  convert "$work/$name.png" -resize 1120x700 -strip -quality 86 "$work/$name-small.webp"
done
cp "$work"/*.webp assets/images/observatory/
