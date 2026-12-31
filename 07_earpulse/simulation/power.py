"""Battery-free power admission and load budgets. All source and current scenarios
are stated assumptions. No RF field strength, PV lux conversion or efficiency claim.
Volt, uA, uF, seconds, uW unless otherwise indicated.
"""
from pathlib import Path
from itertools import product
import numpy as np
import math,csv,json
root=Path(__file__).resolve().parents[1]
dest=root/'validation/power';dest.mkdir(exist_ok=True,parents=True)
def save(name,rows):
    with (dest/(name+'.csv')).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0].keys());w.writeheader()
        for row in rows:w.writerow({k:round(float(x),6) if isinstance(x,(float,np.floating)) else x for k,x in row.items()})
def gate(a=2.49,b=1.62,h=10,v=1.242,vos=0,hys=.006):
    # r7 from VIN to +, r8 to GND, r9 from OUT to +. Neglect output error.
    g=1/a+1/b+1/h
    return ((v+vos+hys/2)*g*a,(v+vos-hys/2)*g/(1/a+1/h))
on,off=gate()
n_on,n_off=gate(a=1.87)
ov=1.25*1.5*(1+5.11/4.75)
uv=1.25*(1+4.99/4.87)
corners=np.array([gate(2.49*a,1.62*b,10*h,v,x,y) for a,b,h,v,x,y in product(*([(.99,1.01)]*3),[1.223,1.260],[-.009,.009],[.002,.008])])
near=np.array([gate(1.87*a,1.62*b,10*h,v,x,y) for a,b,h,v,x,y in product(*([(.99,1.01)]*3),[1.223,1.260],[-.009,.009],[.002,.008])])
def bv(t,b,factor):
    return [factor*v*(1+t*a/(b*c)) for a,c,v in product([.99,1.01],[.99,1.01],[1.21,1.27])]
ovs=bv(5.11,4.75,1.5);uvs=bv(4.99,4.87,1.)
wmin=min(near[:,0]-near[:,1])
windows=[('NFC_start_V',n_on,near[:,0]),('NFC_stop_V',n_off,near[:,1]),('NFC_swing_V',n_on-n_off,near[:,0]-near[:,1]),('PV_start_V',on,corners[:,0]),('PV_stop_V',off,corners[:,1]),('PV_swing_V',on-off,corners[:,0]-corners[:,1]),('OV_V',ov,ovs),('UV_V',uv,uvs)]
save('thresholds',[dict(metric=n,nominal=v,minimum=min(bounds),maximum=max(bounds)) for n,v,bounds in windows])
assert min(ovs)>max(corners[:,0]) and max(uvs)<min(corners[:,1])
# All currents in uA except where explicitly converted from burst duration.
# "High" combines pessimistic cases for sensitivity. It is not a guaranteed IC maximum.
def budget(mode,high):
    iac=(6200 if high else 4500)
    wake=(270 if high else 180)*1e-6
    parts={'two_heads':(2*(2*(5.5 if high else 2.9)+2.2/2.5)+.2),
           'idle_RTC':6 if high else 3,
           'sampling_CPU':iac*wake*32,
           'ST_standby':0,'mail_tx':0,'radio_tx':0}
    if mode=='NFC':
        parts.update(ST_standby=110 if high else 76,mail_tx=(iac+500)*(.005 if high else .003))
    else:parts.update(radio_tx=(14500 if high else 12000)*(.0035 if high else .0021)/2.005)
    vdd=sum(parts.values())
    gate_i=(3.6 if high else 2.4)+1.1+.1+(.8 if high else .2)
    store=vdd+gate_i
    bq=(1.4 if high else .6) if mode=='PV' else 0
    cap=(4 if high else 2) if mode=='PV' else 0
    bal=3.6/.4 if mode=='PV' else 0
    return dict(mode=mode,case='high' if high else 'nominal',**parts,VDD_uA=vdd,VDD_uW=vdd*2.2,unregulated_uA=gate_i,
                balancer_uA=bal,cap_leak_uA=cap,bq_uA=bq,source_uA_at_3V6=store+bq+cap+bal,
                source_uW_at_3V6=3.6*(store+bq+cap+bal))
budgets=[budget(m,k) for m in ['NFC','PV'] for k in [False,True]];save('budget',budgets)
# Conservative boot: charge all decouplers, plus firmware, plus 125 ms no recharge.
# Counts C1 and C6 on heads at reduced voltage in 16 uF equivalent typical.
def boot_loss(c,profile=0,delay=0):
    q=(16 if not profile else 19)*2.2+(3 if not profile else 8)+delay*4500
    return q/c
rows=[]
for value,high in product((65,85,100,120,140,150,175,200,250),[False,True]):
    b=budgets[int(high)]
    d=boot_loss(value,high);tq=(wmin-d)*value
    base=b['unregulated_uA']+b['ST_standby']+b['two_heads']+b['idle_RTC']
    rows.append(dict(effective_uF=value,case=b['case'],instant_drop_V=d,margin_uC_at_min_swing=tq,
        postboot_no_harvest_ms=max(0,tq)/base*1000,boot_with_5ms_busy_drop_V=boot_loss(value,high,.005),
        extinguished_field_from_3V6_ms=(3.6-n_off)*value/b['source_uA_at_3V6']*1000))
save('startup',rows)
# Piecewise current-limited V_EH bench surrogate. No attempt to predict the coupled RF.
# Resolve 32 Hz CPU and 1 Hz I2C as lumped charge packets at event boundaries.
def nfc(vo,imax,cap=150,high=False,dropat=None,series=2700,vf=.27,thresholds=(n_on,n_off)):
    on,off=thresholds
    b=budgets[int(high)];v=0;dt=1/3200;enabled=False;boots=[];stops=[];v_min=10;stable=10
    base=b['unregulated_uA']+b['ST_standby']+b['two_heads']+b['idle_RTC']
    age=0;reports=0;record=[]
    for i in range(24*3200):
        t=i*dt;source=vo if dropat is None or not dropat<=t<dropat+.75 else 0
        available=min(imax,max(0,(source-v-vf)*1e6/(series+100)))
        draw=base if enabled else b['unregulated_uA']
        v=max(0,v+dt*(available-draw)/cap)
        if not enabled and v>=on:
            boots.append(i);enabled=True;age=0;v-=boot_loss(cap,high)
        if enabled:
            age+=1
            if age>400 and age%100==0:v-=b['sampling_CPU']/32/cap
            if age%3200==0:
                v-=b['mail_tx']/cap
                if v>off:reports+=1
            v_min=min(v,v_min)
            if t>15:stable=min(stable,v)
            if v<=off:stops.append(i);enabled=False
        if i%40==0:record.append((t,v,int(enabled)))
    end_age=(age*dt if enabled else 0)
    return dict(source_V=vo,limit_uA=imax,R6_ohm=series,Vf_V=vf,gate_on_V=on,gate_off_V=off,effective_uF=cap,case=b['case'],field_gap_s=0 if dropat is None else .75,
        starts=len(boots),stops=len(stops),first_on_s=boots[0]*dt if boots else '',min_on_V=v_min if boots else '',
        min_after15s_V=stable if stable!=10 else '',end_V=v,final_run_s=end_age,mail_opportunities=reports,
        continuous_15s=int(end_age>=15)),record
rows=[];traces={}
for vo,imax in product((3.,3.2,3.3,3.5,3.8,4.,4.5,5.),(100,200,500,1000)):
    r,series=nfc(vo,imax);rows.append(r)
    if (vo,imax) in [(3.,500),(3.3,100),(3.3,500),(4,500)]:traces[f'{vo}V_{imax}uA']=series
for c,k in product((65,85,100,120,140,150,175,200),(False,True)):
    rows.append(nfc(4.,500,c,k)[0])
r,series=nfc(3.3,500,150,False,13);traces['gap']=series;rows.append(r)
save('nfc',rows)
# Stress cases allow for a higher Vf, series impedance and threshold spread.
extra=[]
for vo,high,series,thresholds in product([3.3,3.6,4.],(0,1),(820,2700,3900),[(n_on,n_off),near[near[:,0].argmax()]]):
    extra.append(nfc(vo,500,150,high,series=series,vf=.32,thresholds=thresholds)[0])
save('nfc_stress',extra)
save('nfc_traces',[dict(time_s=row[0],**{k:seq[i][1] for k,seq in traces.items()}) for i,row in enumerate(traces['gap'])])
# Two GA109F 170 mF cells in series, 0.085 F equivalent. Balancing current V/400k.
# Quantify steady input at solar MPP and post-cold-start recharge. Exclude cold start time.
rows=[]
for b,c in product(budgets[2:],(.053,.085,.102)):
    for eta in (.55,.75,.85):
        avg=b['source_uA_at_3V6']-b['balancer_uA']
        # C*dV/dt = -(I_const + V/Rbalance).
        dark=c*400e3*math.log((avg+ov/.4)/(avg+off/.4))
        cold_min_power=1.77*(b['unregulated_uA']+b['cap_leak_uA']+1.77/.4)/.05
        rows.append(dict(case=b['case'],effective_mF=c*1000,boost_efficiency=eta,
            average_required_at3V6_uW=b['source_uW_at_3V6']/eta,sustain_at_OV_uW=ov*(avg+ov/.4)/eta,
            dark_s_from_OV=dark,cold_5pct_screen_uW=cold_min_power,ideal_energy_to_start_J=.5*c*on*on,
            usable_energy_J=.5*c*(ov**2-off**2)))
save('solar',rows)
# Matched cells and assumed differential leakage. Balancers set a steady bias only.
save('cells',[dict(delta_leak_uA=d,larger_cell_V_maxOV=max(ovs)*.5005+d*.2002/2,
                  equal_initial_charge_assumed=1) for d in [0,1,2,3,4,5,6,8]])
# Constant effective input energy scenarios. 5% cold from a panel clamped at ~0.6 V.
# Approximate stored energy up to 1.77 V conservatively, then 75% at MPPT until startup.
def minutes(p,vlo,vhi,eta,c=.085):
    v=np.linspace(vlo,vhi,3001)
    i=budgets[2]['unregulated_uA']+2+.6+v/.4
    surplus=p*eta-v*i
    if min(surplus)<=0:return None
    return float(np.trapezoid(c*v*1e6/surplus,v))/60
solar=[]
for pin in (150,300,500,750,1000,2000,5000,10000):
    a=minutes(pin,0,1.77,.05);b=minutes(pin,1.77,on,.75)
    solar.append(dict(input_at_each_stage_uW=pin,cold_min=a if a else '',main_min=b if b else '',total_min=a+b if a and b else ''))
save('solar_charge',solar)
print(f'NFC start/stop {n_on:.3f}/{n_off:.3f} V')
print(f'Solar start/stop {on:.3f}/{off:.3f} V, UV/OV {uv:.3f}/{ov:.3f} V')
print('Input current, uA',[(b['mode'],b['case'],round(b['source_uA_at_3V6'],1)) for b in budgets])

# Cell separation. Series cells see equal injected charge on fast ramps.
# On a constant-voltage hold the division is set by leakage and resistors.
# Linear-rail ramps interpolate between those limits for constant leakage.
def stack(low,high,leakdelta,t,voltage=max(ovs)):
    # high is the larger capacitor. Maximize voltage on the smaller unit by
    # assigning it the larger shunt resistance and less leakage.
    g1,g2=1/200200,1/199800
    alpha=(g1+g2)/(low+high)
    qs=high/(low+high)
    dc=g2/(g1+g2)
    bias=leakdelta*1e-6/(g1+g2)
    if t==0:return voltage*qs
    if t==math.inf:return voltage*dc+bias
    return voltage*dc+(bias+voltage*(qs-dc)/(alpha*t))*(-math.expm1(-alpha*t))
screen=[]
for (c1,c2),d,t in product([(106,204),(153,187),(162,178),(170,170)],(0,1,2,5),(0,900,3600,14400,math.inf)):
    v=stack(c1/1e3,c2/1e3,d,t)
    screen.append(dict(smaller_mF=c1,larger_mF=c2,leak_delta_uA=d,ramp_s='hold' if t==math.inf else t,
        peak_rail_V=max(ovs),smaller_cap_V=v,larger_cap_V=max(ovs)-v,exceeds_2V5=int(v>=2.5)))
save('stack_screen',screen)
assert stack(.106,.204,0,0)>2.5
assert max(z['smaller_cap_V'] for z in screen if z['smaller_mF']>=162 and z['leak_delta_uA']<=1)<2.20
