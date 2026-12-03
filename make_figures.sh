#!/bin/bash
# Cut the report's figures out of the declassified PDF into ./figures (needed by the pieces that trace the exhibits).
# usage: ./make_figures.sh CIA-RDP96-00788R001700210016-5.pdf
#   (the 29-page copy from the CIA reading room; needs poppler's pdfimages and ImageMagick)
#
# Each page of the PDF is one scanned image. pdfimages pulls a page's scan out at full resolution,
# then ImageMagick crops each figure out of it by pixel box (WIDTHxHEIGHT+LEFT+TOP) and paints white
# over captions and stray marks that fall inside the box.

set -euo pipefail                      # stop at the first error
PDF=${1:?usage: $0 report.pdf}
OUT="$(cd "$(dirname "$0")" && pwd)/figures"
TMP=$(mktemp -d); trap 'rm -rf "$TMP"' EXIT
mkdir -p "$OUT"
# page N -> path of its scan, extracted into a temporary folder
page() { pdfimages -f "$1" -l "$1" -png "$PDF" "$TMP/p$1"; echo "$TMP/p$1-000.png"; }
P4=$(page 4); P12=$(page 12); P15=$(page 15); P18=$(page 18); P20=$(page 20)
# Exhibit 1: the homunculus, the lateral view, the ventricles
magick "$P4" -crop 1640x700+400+320 +repage -fill white -draw "rectangle 0,480 600,700" -draw "rectangle 1560,0 1640,700" "$OUT/ex1_homunculus.png"
magick "$P4" -crop 1520x560+430+1200 +repage -fill white -draw "rectangle 1380,0 1520,240" "$OUT/ex1_lateral.png"
magick "$P4" -crop 2300x740+0+1862 +repage -fill white -draw "rectangle 0,0 2300,28" -draw "rectangle 0,700 2300,740" "$OUT/ex1_ventricles.png"
# Exhibit 2: the consciousness energy grid, the whole plate
magick "$P12" -crop 2344x700+200+1150 +repage -fill white -draw "rectangle 0,620 2344,700" "$OUT/ex2_grid.png"
# Exhibit 3: the absolute in infinity / click out
magick "$P15" -crop 2380x1010+180+810 +repage "$OUT/ex3_absolute.png"
# Exhibit 4: the cosmic egg and the torus
magick "$P18" -crop 500x390+979+175 +repage "$OUT/ex4_quasar.png"
magick "$P18" -crop 2000x1000+420+975 +repage "$OUT/ex4_cosmic_egg.png"
magick "$P18" -crop 792x690+961+2120 +repage "$OUT/ex4_torus.png"
# Exhibit 5: our galaxy
magick "$P20" -crop 2261x2601+170+339 +repage "$OUT/ex5_galaxy.png"
ls "$OUT"
