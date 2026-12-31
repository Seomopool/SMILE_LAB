"""Partial mass sensitivity calculation from actual printed solid volumes and nominal board panel sizes."""
import csv,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from layout import root,boards
where=root/'validation/mechanical'
parts={p['part']:float(p['volume_mm3'])/1000 for p in csv.DictReader((where/'print.csv').open())}
body=parts['Tissue_jaw']+parts['Window_reference_jaw']+parts['Eye_lid_2x']*2+parts['Gap_5mm']
data=[]
for name,plastic,pcbs in [('clip',body,[]),('NFC',body+parts['NFC_carrier']+parts['NFC_backplate'],['Link','Loop']),
                          ('PV',body+parts['PV_backplate']+parts['Solar_carrier']+parts['Storage_carrier'],['Link','Sun'])]:
    bare=sum(boards[b].w*boards[b].h*boards[b].thick/1000 for b in pcbs+['Eye','Eye'])
    data.append(dict(variant=name,plastic_solid_cm3=round(plastic,4),nominal_board_cm3=round(bare,4),
                     assumed_plastic_g_cm3=1.2,assumed_board_g_cm3=1.85,partial_mass_g=round(plastic*1.2+bare*1.85,2)))
with (where/'mass.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=data[0]);w.writeheader();w.writerows(data)
