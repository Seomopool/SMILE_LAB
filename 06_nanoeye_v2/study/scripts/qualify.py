"""Bench qualification calculations and independent CAD conventions.
Cases model electrical interfaces, photodiode operating windows and system headroom.
Limits in the guide are *proposed engineering screens*. No new physical data.
"""
import csv,math
from itertools import product
import numpy as np
from model import *
from boards import all_boards,OSI
from scipy.optimize import brentq
from scipy.integrate import trapezoid

def signal():
    # Rail scenarios, 1% divider components. Ib sign and temperature can shift the shared reference.
    refs=[];reader=[];capture=[];limit=[];cost=[]
    for fitted,ib,load in product([16,24],[-100,0,30,100,20000],[float('inf'),1000.,10.]):
        for side,v,rt,rb in [('low',1164,10.1,.297),('mid',1200,10,.3),('high',1236,9.9,.303)]:
            req=1/(1/rt+1/rb+1/load)
            v0=v*req/rt;drop=req*fitted*ib*.001
            refs.append(dict(fitted=fitted,bias_each_pA=ib,probe_Mohm=load,corner=side,unloaded_by_input_mV=v0,Ib_shift_mV=-drop,ref_mV=v0-drop,negative_trip_if_offset_minus15mV=v0-drop-15-8.5,positive_trip_if_offset_plus15mV=v0-drop+15+8.5,time5tau_ms=5*req*.1*1000))
    for va,dc_load,pf in product([1.164,1.2,1.236],[.3,1,2],[12,30,55,100]):
        # Rsource chosen from a 0.08 V / 0.1 mA droop envelope, RC a stress case only.
        voh=va-.08;vol=.045;drop=(1.236+dc_load)*.001
        dt=2.2*(800+1000)*pf*.001
        reader.append(dict(rail_V=va,translator_load_uA=dc_load,external_load_pF=pf,VOH_Q_V=voh,VOL_Q_V=vol,
            SEL_high_reserve_mV=1000*(voh-.96),SEL_low_reserve_mV=1000*(.36-vol),
            VA_high_reserve_mV=1e3*(voh-drop-.98),VA_low_reserve_mV=1e3*(.17-vol-drop),
            B_high_reserve_mV=1000*(3.3*.97-.10-3.3*1.03*.70),B_low_reserve_mV=1e3*(3.3*.97*.30-.10),
            linear_RC_10_90ns=dt,edge_cost_pJ=va**2*pf,pulldown_during_40us_pJ=va**2*40,gm_20ns_cable_current_mA=va*pf/20))
    for code in designs:
        n=len(grid(designs[code][0])[0])
        for L,rho in [(0,.18),(100,.18),(300,.18),(500,.18),(500,.8),(1000,.8),(1e4,.8),(1e5,.8)]:
            f=rate(code,light(code,L,rho));ev=f.sum()
            for ms in [100,250,500]:
                # Ceiling on transitions with arbitrary phase plus two boundary edges per line.
                ceiling=2*np.ceil(f*ms/1000).sum()+2*n
                capture.append(dict(code=code,lux=L,rho=rho,window_ms=ms,n=n,events_per_s=ev,fmax_Hz=max(f),
                    change_records_est=2*ev*.001*ms,record_bound=int(ceiling),CAP=12288,record_margin=int(12288-ceiling),
                    with_20pct_reserve=int(ceiling<.8*12288),max_continuous_avg_per_ch_Hz=(12288-2*n)*500/(ms*n),max_ASCII_bytes=int(min(ceiling,12288)*15+90),transmit_ms_if_115200_8N1=(min(ceiling,12288)*15+90)/11.52))
            if L in (0,100,300,500):
                # External READ24 bench load. No bound on slow-input switching current here.
                for pf in [20,55,100]:
                    iq=3*(1.2+3.3)*2  # Sum of per-rail 25 C maxima with valid rail levels.
                    cost.append(dict(code=code,lux=L,rho=rho,reader_C_each_side_pF=pf,reader_3IC_quiescent_25C_uW=iq,
                        reader_B_C_uW=3.3**2*ev*pf*1e-6,core_A_C_uW=1.2**2*ev*pf*1e-6,
                        pulldown_1M_uW=1.2**2*ev*40e-6,apparent_core_uW=power(f,load_pF=pf)+1.2**2*ev*40e-6,
                        GIGA_5V_at10mA_assumed_mW=50,GIGA_5V_at100mA_assumed_mW=500,GIGA_5V_at250mA_assumed_mW=1250))
        for Cx in [.02,.05,.1,.25,.5,1.]:
            c,r=settings(code)
            # Capacitive feedthrough from a single full swing versus 0.5 mV error budget.
            p=c*1e-12
            limit.append(dict(code=code,node_pF=c,kick_budget_mV=.5,mutual_pF=Cx,single_mV=1200*Cx/(c+Cx),
                aggregate_max_pF=c*.5/(1200-.5),leak_limit_pA=10,insulation_from_VCORE_Gohm=1.2*1e3/10,insulation_to_GND_Gohm=.04345*1e3/10,
                reset_peak_mA=(vref+hyst/2)/220.,reset_peak_all_mA=n*(vref+hyst/2)/220.,reset_5tau_us=5*c*325*1e-6,
                all_read_step_mV_12pF=1200*12*n/(n*.2e6),all_read_step_mV_55pF=1200*55*n/(n*.2e6),
                reset_step_per_input_mV_minus1p5=qinj*1e3/c,max_dark_drift_mV=-bias*r*.001,
                dark_after_500ms_mV=-bias*r*.001*(1-math.exp(-.5/(c*r*1e-6)))))
    for k,v in zip(['reference_loading','reader_margins','capture_limits','coupling','bench_power'],[refs,reader,capture,limit,cost]):save(k,v)
def analysis():
    alt=[];minimum=[];pcs=[];useful=[]
    for code,(hd,op,p,cm) in designs.items():
        c,r=settings(code);hi=vref+.5*hyst
        for rho in (.05,.18,.30,.80):
            k=light(code,1,rho)
            for cm2,life in [(cm,None),(cm,100),(470,None),(1000,None),(2200,None)]:
                c2,r2=settings(code,cm2,lif=life)
                for pos,i in [('edge',k.min()),('peak',k.max())]:
                    for events,ms in product([1,2,5],[100,250,500]):
                        target=events*1000/ms
                        need=brentq(lambda a:oscillator(a,c2,r2)[0]-target,0,1e6)
                        minimum.append(dict(code=code,Cext_pF=cm2,mode='IAF' if not life else 'LIF',rho=rho,position=pos,N=events,window_ms=ms,required_pA=need,lux_to_expect_N=need/i,lux_at_threshold=(bias+1000*hi/r2)/i,default_cap=int(cm2==cm)))
        for L,rho in [(0,.18),(10,.18),(100,.18),(300,.18),(500,.18),(500,.8)]:
            current=light(code,L,rho)
            for inj,loss in product([-3.,-1.5,0.,.6,1.5],[-30.,0.,40.,160.]):
                f=rate(code,current,injection=inj,loss=loss)
                reset=max(0,current.min()-loss)*300e-9+1e3*inj/c
                alt.append(dict(code=code,lux=L,rho=rho,charge_pC=inj,loss_pA=loss,reset_low_mV=reset,
                    dark_eq_mV=-loss*r*.001,edge_Hz=min(f),peak_Hz=max(f),rail_uW=power(f),
                    DC_total_uW=source(power(f,load_pF=12)+30),negative_reset_flag_if_firing=int(reset<0 and max(f)>0)))
        # Use a matched current gain change and a fixed 100 ms window for both IAF and LIF. 
        # 20% contrast in the dimmest pixel must create one additional expected event.
        for L in [100,300,500]:
            I=light(code,L,.18)
            for cap in [220,470,1000,2200,10000]:
                for mode,leak in [('IAF',None),('LIF',100)]:
                    f=rate(code,I,cm=cap,lif=leak);dim=rate(code,I*.8,cm=cap,lif=leak)
                    for ms in [100,250,500]:
                        dt=ms/1000;usable=(dim*dt>=2)&((f-dim)*dt>=1)
                        active=min(dim)>=2/dt
                        useful.append(dict(code=code,lux=L,rho=.18,mode=mode,Cext_pF=cap,ms=ms,mean_Hz=f.mean(),N20_min=(f-dim).min()*dt,interval_dim_all=int(active),fraction_matched=usable.mean(),all_match=int(usable.all()),rail_uW=power(f),DC_with_tag_uW=source(power(f,load_pF=12)+30)))
        # Compare design settings to a new grounded-cathode single-pixel fixture.
        for R in sorted(set([r,50.,1000.])):
            for L in [10,100,300,500]:
                i=light(code,L).min()
                for bias_mV in [0,10,20,30,hi]:
                    pcs.append(dict(code=code,Rsh_MOhm=R,lux=L,mV=bias_mV,edge_pA_at_zero=i,linear_loss_pA=1000*bias_mV/R,
                        diode_n1p5_loss_pA=38.55*1000/R*math.expm1(bias_mV/38.55),available_linear_pA=i-bias-1000*bias_mV/R,
                        diode_n1p5_available_pA=i-bias-38.55*1000/R*math.expm1(bias_mV/38.55)))
    save('charge_polarity',alt);save('operating_point',pcs);save('matched_readout',useful)
    # Repeated default Cext rows above are identical. Keep one.
    save('minimum_light',[dict(row) for row in dict.fromkeys(tuple(v.items()) for v in minimum)])
def land():
    shapes=[];entries=[];lengths=[]
    boards=all_boards()
    with (BASE/'checks'/'lengths.csv').open() as fd:
        lens={(r['board'],r['net']):(float(r['total_trace_mm']),int(r['vias'])) for r in csv.DictReader(fd)}
    for hd in heads:
        b=boards[hd]
        for c in b.components:
            if c.part=='SFH2704':
                for p in c.actual():
                    for delta in (-.525,.525):
                        shapes.append(dict(board=hd,ref=c.ref,pad=p.n,net=p.net,center_X_mm=p.x+delta,center_Ydown_mm=p.y,width_mm=.75,height_mm=.30,foil_um=120,metal_open_fraction=.45/(1.9*.4),status='review only, separate from native default paste'))
        # Adjacent copper/body screening. Positive margins alone do not verify the solder process.
        if hd!='P16':
            ds=[c for c in b.components if c.ref.startswith('D')]
            sx,sy=(2.,1.8) if hd.startswith('S') else (2.,1.25)
            for j,c in enumerate(ds):
                for w in ds[j+1:]:
                    dx,dy=abs(w.x-c.x),abs(w.y-c.y)
                    gap=math.hypot(max(0,dx-sx),max(0,dy-sy))
                    if gap>.85:continue
                    g=min(math.hypot(max(0,abs(a.x-bb.x)-(a.w+bb.w)/2),max(0,abs(a.y-bb.y)-(a.h+bb.h)/2)) for a in c.actual() for bb in w.actual())
                    entries.append(dict(board=hd,diode=c.ref,other=w.ref,center_pitch_mm=max(dx,dy),body_gap_nom_mm=gap,body_gap_if_size_plus100um_and_placements_75um_inward=gap-.25,copper_pad_gap_mm=g,mask_web_if_50um_each_mm=g-.10))
        for i in range(1,4*heads[hd][1]+1):
            n='M%02d'%i
            (x,a),(y,b2)=lens[hd,n],lens['CORE24',n]
            lengths.append(dict(board=hd,M=n,head_mm=x,main_mm=y,electrical_trace_mm=x+y,via_head=a,via_core=b2,
                assumed_pF_015_per_mm=.15*(x+y),assumed_other_pF=20-.15*(x+y)))
    assert len(shapes)==160 and len(lengths)==80
    save('stencil_review',shapes);save('placement_gap',entries);save('path_lengths',lengths)
if __name__=='__main__':
    signal();analysis();land();print('Electrical screens and layout sensitivity complete')
