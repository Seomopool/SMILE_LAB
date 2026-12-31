"""Rail, pedestal and data-reduction feasibility studies.
These are sensitivity cases, not automatic ECOs. Primary PCB uses 1.2 V.
"""
from model import *
from itertools import product
import csv
def run():
    rail=[];edges=[];sample=[];scope=[];ped=[]
    for k,(hd,op,p,cm) in designs.items():
        m=heads[hd][1]*4;c,r=settings(k)
        for vs,rbot,frac in [(v,.30,.03) for v in [.9,1.,1.08,1.10,1.12,1.15,1.20,1.25]]+[(1.8,.2,.03),(1.12,.3,.01)]:
            lo=vs*(1-frac);hi=vs*(1+frac)
            vh=vs*1e3*rbot/(rbot+10.)
            below=lo<1.08
            for L,rho in [(0,.18),(100,.18),(300,.18),(500,.8)]:
                x=light(k,L,rho)
                # Assume the same Iq and event charge law as 1.2 V except for the pad capacitance.
                f=rate(k,x,vthr=vh)
                idle=power(f*0,rails=vs)
                u=power(f,rails=vs,load_pF=12)
                rail.append(dict(code=k,V=vs,tol_pct=round(frac*100,1),min_V=lo,max_V=hi,Vref_mV=vh,Rbot_k=round(rbot*1e3),
                  switch_min_ok=int(not below),reader_min_ok=int(lo>=1.10),margin_SEL_mV=(lo-.08-.96)*1000,bracket_1p4V_VA_reserve_mV=1000*(lo-.08-.0033-.98) if vs<=1.25 else '',
                  lux=L,rho=rho,model_static_uW=idle,min_Hz=min(f),mean_Hz=f.mean(),model_rail_12pF_uW=u,model_total_DC_uW=source(u+30),valid_design=int(vs==1.2)))
        for L,rho in [(100,.18),(300,.18),(500,.8)]:
            f=rate(k,light(k,L,rho));rate_all=f.sum()
            for ms in (100,250,500):
                t=ms/1000;current=power(f,load_pF=12)
                # 16-bit window ID, 8-bit status, 8-bit config code. Excludes air-interface overhead.
                ev=math.ceil(rate_all*t)
                fbits=16;cbits=math.ceil(math.log2(max(f)*t+2))
                for kind,payload in [('rising edges only',21*ev),('rate16',m*fbits),('packed_counts',m*cbits),('2bit_pose_and_valid',3)]:
                    total=payload+32
                    available=((49-2)*.75-current)*t
                    sample.append(dict(code=k,lux=L,rho=rho,window_ms=ms,mode=kind,estimated_events=ev,counter_bits=cbits,packet_bits=total,
                    payload_plus_record_bps=total/t,max_energy_if_only_TX_nJ_per_bit=available*1e3/total,
                    max_energy_after10uW_idle_500nJ_wake_nJ_per_bit=(available-10*t-.5)*1e3/total))
            for overhead in [2,4]:
                for dep in [30,50,70]:
                    for eta in [.60,.75,.9]:
                        budget=(current+30)/eta+overhead
                        RF=budget/(dep/100)
                        edges.append(dict(code=k,lux=L,rho=rho,DC_overhead_uW=overhead,reg_eff=eta,rectifier_eff_pct=dep,required_DC_uW=budget,antenna_accepted_uW=RF,antenna_accepted_dBm=10*math.log10(RF/1000),DC_margin_uW=49-budget))
        # Deliberate bounded test of a possible future reset/bleed bias. No connection on R12.
        # Assume external stiff Vped. Re-reference comparator to 34.95 mV above it.
        for Vp,bleed,loss,q in product([0.,20.],[None,100.],[40.,160.],[-1.5,.60]):
            if (not Vp and bleed) or (Vp and not bleed):continue
            for L,rho in [(0,.18),(100,.18),(500,.8)]:
                I=light(k,L,rho)
                r2=1/(1/r+(1/bleed if bleed else 0))
                # Refer membrane voltages to Vped. Photodiode cathode stays grounded.
                eff=loss+1000*Vp/r
                f=oscillator(I,c,r2,loss=eff,injection=q)[0]
                piloss=Vp-r2*.001*eff
                ped.append(dict(code=k,lux=L,rho=rho,proposed_external_pedestal_mV=Vp,bleed_Mohm=bleed or 'DNP',loss_pA=loss,charge_pC=q,
                    linear_dark_equilibrium_mV=piloss,reset_low_mV=Vp+q*1000/c,edge_Hz=min(f),mean_Hz=f.mean(),
                    sensor_uW_excluding_pedestal=power(f),requires_new_hardware=int(Vp>0)))
    for n in [16,24]:
        for limit in [10,20,30,40,80,100,500,1000]:
            for dt in [2,4,5,10,20,50,100,250,500]:
                scope.append(dict(channels=n,pulse_us=limit,max_gap_us=dt,ADC_per_channel_kS_s=1000/dt,
                  single_ADC_required_MS_s=n/dt,three_sample_requirement_MS_s=3*n/limit,phase_random_detect_probability=min(1,limit/dt),
                  qualifies_three_gap_rule=int(limit>=3*dt)))
    for f,content in [('rail_options',rail),('rf_to_dc',edges),('transport',sample),('sampler',scope),('pedestal_study',ped)]:save(f,content)
if __name__=='__main__':run()
