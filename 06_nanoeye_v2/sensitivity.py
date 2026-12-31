"""Illustrative on-axis 555 nm Lambertian scene; no measured LED response."""
import math
pitch_x,pitch_y=2.4,1.5 # mm
x,y=3*pitch_x,5*pitch_y
print('center diagonal, conservative window diagonal, mm',math.hypot(x,y),math.hypot(x+1.12+2*.01,y+.95))
print('cos^4 geometric corner factor', (1+(math.hypot(x,y)/16)**2)**-2)
for lux in [1,10,100,500,1000,10000,100000]:
    current=lux*.18*.8/(4*2**2)/683*.42e-6*.25
    print(lux,'lux',round(current*1e12,2),'pA',*[round(current*.1/(c*1e-12*.03),3) for c in (100,1000)],'ideal pulses/100ms at 100pF and 1nF')
