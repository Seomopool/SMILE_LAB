"""Create temporary CAD board meshes and label positions for the optional review renders."""
from mechanics import pcb,exporters
from easy import silk,all_boards
from pathlib import Path
import sys,json
out=Path(sys.argv[1]);out.mkdir(exist_ok=True,parents=True)
for n,b in all_boards().items():
    exporters.export(pcb(b),str(out/(n+'.stl')),tolerance=.009,angularTolerance=.12)
    positions={c.ref:tuple(silk(b,c)) for c in b.components if c.side=='F' and silk(b,c)}
    (out/(n+'.json')).write_text(json.dumps(positions))
    print(n,len(positions))

