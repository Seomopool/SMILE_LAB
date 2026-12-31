#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
mkdir -p tmp/pdfs output/pdf
for b in Eye Link Loop Sun; do
    kicad-cli sch export pdf --exclude-pdf-property-popups --exclude-pdf-hierarchical-links -o "tmp/pdfs/$b.pdf" "hardware/$b/$b.kicad_sch"
    rm -f "hardware/$b/$b.kicad_prl"
done
python tools/figures.py
python tools/book.py
