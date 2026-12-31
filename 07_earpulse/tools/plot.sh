#!/bin/sh
# Review-only manufacturing data. Check assembly variant and package dimensions before use.
set -eu
cd "$(dirname "$0")/.."
python tools/verify.py
[ "$#" -gt 0 ] || set -- Eye Link Sun Loop
for b in "$@";do
    input=hardware/$b/$b.kicad_pcb
    out=hardware/review/$b
    mkdir -p "$out" validation/plots
    cu=F.Cu,B.Cu
    if [ "$b" = Link ];then cu=F.Cu,In1.Cu,In2.Cu,B.Cu;fi
    layers="$cu,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,Edge.Cuts"
    if [ "$b" != Loop ];then layers="$layers,F.Paste";fi
    if [ "$b" = Eye ];then layers="$layers,B.Paste";fi
    kicad-cli pcb export gerbers --precision 6 --subtract-soldermask --check-zones --no-protel-ext --layers "$layers" -o "$out/" "$input"
    kicad-cli pcb export drill --excellon-units mm -o "$out/" "$input"
    kicad-cli pcb export pos --side both --units mm --format csv -o "validation/plots/$b.csv" "$input"
    rm -f "hardware/$b/$b.kicad_prl"
done
