#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
mkdir -p docs/boards
[ "$#" -gt 0 ] || set -- Eye Link Sun Loop
for b in "$@"; do
    kicad-cli pcb render --width 1420 --height 1500 --quality high --background transparent --rotate 18,0,-14 --zoom .69 -o "docs/boards/$b.png" "hardware/$b/$b.kicad_pcb"
    rm -f "hardware/$b/$b.kicad_prl"
done
kicad-cli pcb render --side bottom --width 1000 --height 1000 --quality high --background transparent --zoom .83 -o docs/boards/Eye-sensor.png hardware/Eye/Eye.kicad_pcb
rm -f hardware/Eye/Eye.kicad_prl
