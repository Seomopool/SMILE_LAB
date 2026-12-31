#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
mkdir -p validation/kicad docs/sheets
[ "$#" -gt 0 ] || set -- Eye Link Sun Loop
for b in "$@"; do
    dest=validation/kicad/$b
    file=hardware/$b/$b
    kicad-cli sch erc --exit-code-violations -o "$dest.erc" "$file.kicad_sch"
    kicad-cli pcb drc --exit-code-violations --refill-zones --save-board --schematic-parity --all-track-errors -o "$dest.drc" "$file.kicad_pcb"
    kicad-cli sch export netlist --format kicadxml -o "$dest.xml" "$file.kicad_sch"
    kicad-cli sch export svg --output docs/sheets/ "$file.kicad_sch"
    rm -f "$file.kicad_prl"
    # Keep only relative paths in the archived netlist.
    python - "$dest.xml" <<'PYNET'
from pathlib import Path
import sys
p=Path(sys.argv[1]);p.write_text(p.read_text().replace(str(Path.cwd())+'/',''))
PYNET
done
