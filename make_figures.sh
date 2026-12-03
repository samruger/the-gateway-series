#!/bin/bash
# Cut the head drawing and the report's other figures out of the report PDF into ./figures.
# Every piece needs figures/head.png; twelve pieces also trace the other exhibits.
#
# usage: ./make_figures.sh ["Analysis and Assessment of Gateway Process.pdf"]
#   The PDF is the complete 30-page copy kept in this repo (it has page 25, which most copies lack).
#   Needs poppler's pdfimages and ImageMagick.
#
# Each page of the PDF is one scanned image. pdfimages pulls a page's scan out at full resolution.
# ImageMagick then maps the part we want into the figure's own pixel frame with one affine
# transform (AffineProjection "sx,rx,ry,sy,tx,ty": x' = sx*x + ry*y + tx, y' = rx*x + sy*y + ty).
# The transform scales the scan, straightens its slight tilt (about 1 degree) and moves the figure
# to the origin; the viewport sets the output size. These frames are the ones the drawing code was
# written against, so its coordinates (the plane corners in head.png, the erase boxes and label
# positions in the exhibits) land on the same spots. Finally white is painted over captions and
# stray marks that fall inside a figure.
#
# Pages 18 and 19 (Exhibits 4 and 5) are 200 dpi greyscale scans; the rest are 400 dpi black and white.

set -euo pipefail                      # stop at the first error
HERE="$(cd "$(dirname "$0")" && pwd)"
PDF=${1:-"$HERE/Analysis and Assessment of Gateway Process.pdf"}
OUT="$HERE/figures"
TMP=$(mktemp -d); trap 'rm -rf "$TMP"' EXIT
mkdir -p "$OUT"

# page N -> path of its scan (greyscale), extracted into a temporary folder
page() { pdfimages -f "$1" -l "$1" -png "$PDF" "$TMP/p$1"; magick "$TMP/p$1-000.png" -colorspace Gray "$TMP/p$1-000.png"; echo "$TMP/p$1-000.png"; }

# cut SCAN WIDTH HEIGHT "sx,rx,ry,sy,tx,ty" OUT.png [extra ImageMagick options...]
cut() {
    local src=$1 w=$2 h=$3 m=$4 out=$5; shift 5
    magick "$src" -virtual-pixel white -background white -define distort:viewport="${w}x${h}+0+0" \
        -distort AffineProjection "$m" +repage "$@" "$OUT/$out"
}

P4=$(page 4); P12=$(page 12); P15=$(page 15); P18=$(page 18); P19=$(page 19)
# the two greyscale pages print their line work in mid-grey: stretch it so paper is white and lines black,
# like the black-and-white pages. Their drawings also get "-morphology Erode Disk:1" (grows the dark lines
# by a pixel), which brings them to the line weight of the 300 dpi copy the pieces were tuned on.
for p in "$P18" "$P19"; do magick "$p" -level 45%,92% "$p"; done

# The head in planes (Exhibit 2, printed page 10), placed on a 1000x1500 canvas: the frame of the scan
# the series was first drawn from, which the plane corners at the top of the_gateway_series.py use.
cut "$P12" 1000 1500 0.978649,-0.011772,0.012099,0.958554,-1191.281794,-1464.561602 head.png \
    -fill white -draw "rectangle 515,778 562,800"          # a stray dash under the drawing

# Exhibit 1 (printed page 2): the homunculus, the lateral view, the ventricles
cut "$P4" 1640 700 0.750226,-0.015724,0.015724,0.750226,-388.387101,-268.27814 ex1_homunculus.png \
    -fill white -draw "rectangle 0,480 600,700" -draw "rectangle 1560,0 1640,700"
cut "$P4" 1520 560 0.749459,-0.015546,0.015546,0.749459,-415.872713,-1158.304175 ex1_lateral.png \
    -fill white -draw "rectangle 1380,0 1520,240"
cut "$P4" 2300 740 0.75211,-0.01346,0.01346,0.75211,17.393879,-1840.300188 ex1_ventricles.png \
    -fill white -draw "rectangle 0,0 2300,28" -draw "rectangle 0,700 2300,740"

# Exhibit 2 (printed page 10): the consciousness energy grid, the whole plate
cut "$P12" 2344 700 0.751881,-0.011637,0.011637,0.751881,-185.652808,-1113.7768 ex2_grid.png \
    -fill white -draw "rectangle 0,620 2344,700"

# Exhibit 3 (printed page 13): the absolute in infinity / click out
cut "$P15" 2364 1010 0.749677,-0.011292,0.011292,0.749677,-150.635491,-752.220747 ex3_absolute.png

# Exhibit 4 (printed page 16): the quasar photograph, the cosmic egg, the torus
cut "$P18" 500 390 1.492286,-0.026183,0.026183,1.492286,-949.46643,-102.578215 ex4_quasar.png
cut "$P18" 2000 1000 1.499132,-0.020172,0.020172,1.499132,-389.589657,-921.797424 ex4_cosmic_egg.png \
    -morphology Erode Disk:1
cut "$P18" 792 690 1.497945,-0.018416,0.018416,1.497945,-923.555407,-2081.292499 ex4_torus.png \
    -morphology Erode Disk:1

# Exhibit 5 (printed page 17): our galaxy
cut "$P19" 2261 2601 1.492564,-0.007179,0.007179,1.492564,-137.874083,-310.603212 ex5_galaxy.png \
    -morphology Erode Disk:1

ls "$OUT"
