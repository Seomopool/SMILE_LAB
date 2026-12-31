"""Sensor power, timing, illumination, noise and bring-up tables.
Run offline, with no measurement hardware. Inputs are bundled derived or measured data.
"""
from model import *
from itertools import product
from scipy.integrate import trapezoid
import hashlib
def measured():
    ledgers=[];sweeps=[];base=DATA/'v1'
    for label,tag in [('lit','143624'),('covered','144141_covered')]:
        name='vcc_down_20261229_'+tag
        readings={};sweeps.append(readings)
        with np.load(base/(name+'.npz')) as raw,(base/(name+'.csv')).open() as records:
            for r in csv.DictReader(records):
                vs=float(r['vcc_set']);sec=float(r['seconds'])
                repeat=vs in readings;x=raw['last_long' if repeat else f'{vs:.3f}']
                assert x.shape==(round(sec*2000),16)
                high=x>=.7*vs;low=x<=.3*vs
                last=np.maximum.accumulate(np.where(low|high,np.arange(len(x))[:,None],-1),axis=0)
                state=np.where(last<0,-1,high[np.maximum(last,0),np.arange(16)])
                hz=((state[1:]==1)&(state[:-1]==0)).sum(0)/sec
                assert np.allclose(hz,[float(r['PD%d_Hz'%k]) for k in range(1,17)],atol=1e-8,rtol=0)
                v=float(r['vcc_V']);uA=float(r['vcc_A'])*1e6
                widths=[]
                for f in (x>vs*.5).T:
                    edges=np.where(f[1:]!=f[:-1])[0];widths.extend(np.diff(edges)[int(f[0])::2])
                entry=dict(condition=label,set_V=vs,repeat=int(repeat),duration_s=sec,actual_V=v,ref_mV=1e3*float(r['vth_V']),supply_uA=uA,rail_uW=v*uA,signed_ref_nW=float(r['vth_V'])*float(r['vth_A'])*1e9,tripped=int(r['limit_tripped']),active=(hz>0).sum(),mean_Hz=hz.mean(),median_Hz=np.median(hz),sd_Hz=hz.std(),duty_pct=100*(x>vs/2).mean(),high_width_ms=np.mean(widths)*.5 if widths else '',held_high=' '.join(map(str,np.where((x>vs/2).all(0))[0]+1)),recounted=16,**{f'pd{k+1}_Hz':vv for k,vv in enumerate(hz)})
                ledgers.append(entry)
                if not repeat:readings[vs]=entry
    comp=[]
    for v in sorted(set(sweeps[0])&set(sweeps[1])):
        l,d=(s[v] for s in sweeps)
        n=(l['mean_Hz']-d['mean_Hz'])*16
        comp.append(dict(set_V=v,lit_uW=l['rail_uW'],covered_uW=d['rail_uW'],lit_Hz=l['mean_Hz'],covered_Hz=d['mean_Hz'],lit_width_ms=l['high_width_ms'],active_lit=l['active'],differential_nJ_event=(l['rail_uW']-d['rail_uW'])*1e3/n if n>0 else '',either_tripped=max(l['tripped'],d['tripped'])))
    save('v1_recount',ledgers);save('v1_paired',comp)
    bench=next(r for r in comp if r['set_V']==1.2);print('1.2 V historical',bench)
    return bench
def safediv(a,b):
    a,b=np.broadcast_arrays(a,b)
    return np.divide(a,b,out=np.full_like(a,np.inf,dtype=float),where=b>0)
def noise(I,t,c,r):
    """Indicative independent rms charge at the end of an integration (pC).
    Shot noise for constant input, extra dark/bias 40 pA. kT/C reset plus
    Johnson shunt contribution bounded by kT/C, using the actual RC response.
    """
    q=1.602176634e-19;kT=1.380649e-23*298.15
    tau=c*r*1e-6;u=-np.expm1(-2*t/tau)
    sh=np.sqrt(q*(I+bias)*1.e-12*tau*.5*u)*1e12
    j=np.sqrt(kT*c*1e-12*u)*1e12
    reset_q=np.sqrt(kT*c*1e-12)*1e12
    return sh,j,reset_q,np.sqrt(sh**2+j**2+reset_q**2)
def trials(bench):
    rows=[];pix=[];comparison=[];energy=[];phy=[];angular=[];temporal=[];frames=[];resolve=[];direct=[]
    levels=(0,.1,1,10,100,300,500,1000,1e4,1e5)
    for code,(hd,opt,params,cm) in designs.items():
        geom=details(code);dt,ny,_,_=heads[hd];n=ny*4;c,r=settings(code);hi=vref+hyst/2;lo=vref-hyst/2
        opt0=rays(code)
        for j,(pos,w) in enumerate(zip(grid(hd)[1],opt0[2])):
            center=np.average(opt0[0][j],weights=w,axis=0)
            angular.append(dict(code=code,element=j+1,x_mm=pos[0],y_mm=pos[1],x_tan=center[0],y_tan=center[1],factor=w.mean(),relative=w.mean()/opt0[2].mean(1).max(),pitch=heads[hd][2]))
        for d in [1,1.5,2,2.5,3,5,8]:
            width=geom['span_x_2m']*d/2;height=geom['span_y_2m']*d/2
            f=params[0];delta=f*f/(d*1e3-f) if opt.startswith('CIL') else 0
            frames.append(dict(code=code,distance_m=d,width_m=width,height_m=height,body_170cm_px_equiv=ny*1.7/height,body_50cm_px_equiv=4*.5/width,center_floor_clearance_m=1-height/2,headroom_both_up_m=1+height/2-2.15,focus_shift_from_infinity_mm=delta if delta else ''))
        for L,rho,spd in product(levels,[.05,.18,.30,.80],['LED','D65']):
            I=light(code,L,rho,spd,opt0);freq,fail=oscillator(I,c,r)
            first=oscillator(I,c,r,first=True)[0];fL=rate(code,I,lif=100)
            fV1=oscillator(I,100000+c-cm,r,vthr=35.,td=.00185,injection=0)[0]
            peak=int(I.argmax());edge=int(I.argmin())
            init=np.maximum(I-bias,0)*300e-9+1000*qinj/c
            total=power(freq);mx=power(freq,quies_nA=630.,ev_pJ=2000,load_pF=30)
            key=dict(code=code,spd=spd,lux=L,rho=rho)
            rows.append(dict(**key,edge_pA=I[edge],center_pA=I[peak],edge_Hz=freq[edge],center_Hz=freq[peak],mean_Hz=freq.mean(),first_center_ms=safediv(1000,first[peak]),first_edge_ms=safediv(1000,first[edge]),quiet_100ms=np.maximum(0,1-.1*freq).sum(),full_intervals_100ms=np.clip(freq*.1-1,0,1).sum(),quiet_500ms=np.maximum(0,1-.5*freq).sum(),full_intervals_500ms=np.clip(freq*.5-1,0,1).sum(),stuck=int(fail.sum()),dead_fraction=freq.max()*dead,events_per_s=freq.sum(),rail_uW=total,DC_sensor_uW=source(total),spare_of_49_DC_uW=49-source(total),DC_24fitted_uW=source(total+(24-n)*.081*rails),rail_1V8_uW=power(rate(code,I,vthr=1800*200/10200),rails=1.8),DC_stress_uW=source(mx,.60,4.),LIF_mean_Hz=fL.mean(),LIF_rail_uW=power(fL),V1_timing_proxy_Hz=fV1.mean()))
            periods=safediv(1,freq);sh,j,no,noiseq=noise(I,periods-dead,c,r)
            vpk=hi+(np.maximum(0,I-bias-hi*1000/r))*dead/2*1e3/c
            delta_f=freq-rate(code,I*.8)
            p100=np.clip(freq*.1,0,1);p500=np.clip(freq*.5,0,1)
            for q in range(n):
                pix.append(dict(**key,pixel=q+1,Iph_pA=I[q],C_pF=c,R_eff_Mohm=r,reset_mV=init[q],swing_mV=hi-init[q],Q_pC=c*(hi-init[q])*.001,f_Hz=freq[q],period_ms=periods[q]*1000,first_ms=safediv(1000,first[q]),counts_100ms=freq[q]*.1,counts_500ms=freq[q]*.5,p0_100=1-p100[q],p0_500=1-p500[q],p2_100=np.clip(.1*freq[q]-1,0,1),p2_500=np.clip(.5*freq[q]-1,0,1),delta20_counts_100ms=.1*delta_f[q],hard_reset_fail=int(fail[q]),Vpeak_linear_mV=vpk[q],dead_fraction=freq[q]*dead,shot_fC=1000*sh[q] if freq[q] else '',shunt_fC=1000*j[q] if freq[q] else '',reset_fC=1000*no,jitter_floor_us=1e6*noiseq[q]/max(I[q]-bias-hi*1000/r,1e-9) if freq[q] else '',LIF_Hz=fL[q],V1_proxy_Hz=fV1[q]))
            if spd=='LED' and L in (100,300,500) and rho==.18:
                for Qname,q in [('corner',edge),('inner',peak)]:
                    for T in [.1,.25,.5]:
                        counts=freq[q]*T
                        def mincontrast(target):
                            if counts<target:return ''
                            lo0,hi0=0.,1.
                            for b in range(30):
                                md=(hi0+lo0)/2
                                if (freq[q]-rate(code,I[q]*(1-md)))*T>=target:hi0=md
                                else:lo0=md
                            return hi0*100
                        resolve.append(dict(**key,where=Qname,window_ms=T*1000,Hz=freq[q],p_full_interval=np.clip(counts-1,0,1),delta20_events=delta_f[q]*T,contrast_one_expected_count_pct=mincontrast(1),contrast_two_expected_counts_pct=mincontrast(2),Hz_window_for_two=0.5*freq[q],timing_20pct_delta_in_sigma=delta_f[q]/(.02*2**.5*freq[q]) if counts>=2 else ''))
        # Photodiode surface exposed to direct illuminance, outside diffuse model.
        for L in [100,500,1000,1e4,1e5]:
            curr=L*conversion(dt,'LED')
            f,stuck=oscillator(curr,c,r)
            direct.append(dict(code=code,direct_lux=L,unfiltered_nA=curr/1000,clamp_mV=max(curr-bias,0)*300e-9,linear_peak_before_reset_mV=hi+(curr-bias-hi*1000/r)*dead/2*1000/c,reset_latch_risk=int(stuck),linear_model_unreliable=int(curr/c*dead/2*1000+hi>100 or stuck),linear_Hz=f))
        for L,rho in [(0,.18),(100,.05),(100,.18),(300,.18),(500,.18),(500,.8),(100000,.8)]:
            I=light(code,L,rho)
            for mode,life,cp,delay,inj,thr in [('V2 IAF',None,cm,dead,qinj,vref),('V2 LIF',100,cm,dead,qinj,vref),('V1 response',None,1e5,.00185,0,35.),('V2 470p',None,470,dead,qinj,vref),('V2 2n2',None,2200,dead,qinj,vref)]:
                c2,r2=settings(code,cp,lif=life)
                f=oscillator(I,c2,r2,vthr=thr,td=delay,injection=inj)[0]
                comparison.append(dict(code=code,L=L,rho=rho,model=mode,channels=n,Cext_pF=cp,mean_Hz=f.mean(),min_Hz=f.min(),mean_N100=f.mean()*.1,mean_N500=f.mean()*.5,unreachable=(f==0).sum(),rail_uW=power(f) if not mode.startswith('V1') else '',max_2event_updates_per_s_all_pixels=.5*f.min()))
            f=rate(code,I);idle=power(f*0);d=power(f)-idle
            for pop in sorted(set([n,24])):
                pad=np.pad(f,(0,pop-n))
                # Upper comparison with 1 M reader input bleed. Reader rails excluded.
                for name,iq,ev,cl,eff,oh,load,tag in [
                    ('bare',81,250,0,.75,2,0,0),('budget',81,250,12,.75,2,0,30),
                    ('stressed',630,2000,30,.6,4,0,30),('legacy_event_cost',81,bench['differential_nJ_event']*1e3,12,.75,2,0,30),
                    ('reader_load_only',81,250,55,.75,2,1,0)]:
                    dyn=pad.sum()*(ev+cl*rails**2)*1e-6
                    bleed=load*rails**2*pad.sum()*40.e-6
                    static=power(pad*0,quies_nA=iq)
                    total=static+dyn+bleed
                    avail=(49-oh)*eff-total
                    energy.append(dict(code=code,case=name,lux=L,reflectance=rho,fitted=pop,active_channels=n,events_per_s=pad.sum(),static_rail_uW=static,dynamic_rail_uW=dyn,bleed_rail_uW=bleed,rail_uW=total,eta=eff,PMIC_DC_uW=oh,sensor_DC_uW=source(total,eff,oh),other_rail_limit_uW=avail,host_rail_allowance_uW=tag,total_DC_uW=source(total+tag,eff,oh),DC_margin_uW=49-source(total+tag,eff,oh),host_limit_nJ_per_100ms=avail*100,host_limit_nJ_per_500ms=avail*500,host_limit_nJ_event=avail*1000/pad.sum() if pad.sum() else '',minimum_eta_pct=100*(total+tag)/(49-oh)))
        for n2 in set([n,24]):
            for name,f in [('idle',0),('100Hz',100),('1kHz',1000),('limit',1/dead)]:
                ff=np.r_[np.full(n,f),np.zeros(n2-n)]
                phy.append(dict(code=code,fitted=n2,condition=name,events_per_s=f*n,rail_uW=power(ff),bare_dc_uW=source(power(ff)),dc_12pF_30uW_host=source(power(ff,load_pF=12)+30),dc_2nJ_30pF_hot=source(power(ff,load_pF=30,quies_nA=630,ev_pJ=2000),.6,4)))
    for name,rr in [('illumination',rows),('photocurrent_by_pixel',pix),('angles',angular),('framing',frames),('contrast',resolve),('circuit_comparison',comparison),('rf_budget',energy),('power_extremes',phy),('direct_light_fault',direct)]:save(name,rr)
def sensitivities():
    rows=[];corn=[];optics=[];small=[];fixtures=[]
    for code in designs:
        I=light(code,1,.18);edge=I.argmin();peak=I.argmax();hd,opt,p,cm=designs[code]
        c,R=settings(code)
        for L in [100,300,500]:
            for name,kwargs in [('base',{}),('probe10M+12p',dict(probe=True)),('LIF100M',dict(lif=100)),('Rsh10k',dict(rsh=.01)),('Rsh5M',dict(rsh=5)),('Rsh50M',dict(rsh=50)),('Rsh1G',dict(rsh=1000)),('Rsh10G',dict(rsh=10000)),('bias25_max+switch',dict(loss=160)),('bias_hot+switch',dict(loss=20910)),('contamination',dict(loss=540)),('reversed leakage',dict(loss=-100)),('offset+',dict(offset=15)),('offset-',dict(offset=-15)),('offset_hot+',dict(offset=22)),('offset_hot-',dict(offset=-22)),('inj+',dict(injection=3)),('inj-',dict(injection=-3)),('inj0',dict(injection=0)),('fast',dict(td=40e-6)),('slow',dict(td=400e-6)),('slow_ramp',dict(td=.002)),('rail_lo_R_lo',dict(vthr=1164*.297/(10.1+.297))),('rail_hi_R_hi',dict(vthr=1236*.303/(9.9+.303))),('lowref',dict(vthr=25)),('highref',dict(vthr=55)),('additional_50p',dict(cm=cm+50)),('loading1pF',dict(cm=cm+1)),('r_on_hi',dict(ron=325)),('r_on_lo',dict(ron=220)),('hyst_10mV',dict(h=10)),('hyst_24mV',dict(h=24))]:
                f=rate(code,L*I,**kwargs)
                rows.append(dict(code=code,lux=L,scenario=name,edge_Hz=f[edge],inner_Hz=f[peak],avg_Hz=f.mean(),zero_Hz=(f==0).sum(),p2_100ms=np.clip(f*.1-1,0,1).mean(),p2_500ms=np.clip(f*.5-1,0,1).mean(),false_dark_Hz=rate(code,0,**kwargs),low_threshold_mV=kwargs.get('vthr',vref)+kwargs.get('offset',0)-.5*kwargs.get('h',hyst)))
            # Compare constant small-signal R and an exponential diode with the same slope at 0.
            for n in [1.,1.5,2.]:
                v=np.linspace(0,vref+hyst/2,512);vt=25.7*n
                for r in sorted({R,50.,1000.}):
                    for q in [edge,peak]:
                        loss=vt*1e3/r*np.expm1(v/vt)+bias
                        reach=I[q]*L>max(loss)
                        first=trapezoid(.001*c/(I[q]*L-loss),v)+dead/2 if reach else np.inf
                        small.append(dict(code=code,lux=L,pixel=q+1,Rsh_at_zero_Mohm=r,ideality=n,reach=int(reach),top_loss_pA=loss[-1],exponential_first_ms=first*1000,linear_first_ms=safediv(1000,oscillator(I[q]*L,c,r,first=True)[0])))
            # Parameter cloud, not a manufacturing yield estimate. One independent draw per pixel.
            rng=np.random.default_rng(611)
            for name,var in [('typical',0),('adverse_25C',1),('hot_bound',2)]:
                N=4096;shape=(N,len(I));rand=lambda a,b:rng.uniform(a,b,shape)
                vcc=rng.uniform(1164,1236,(N,1));rb=.3*rng.uniform(.99,1.01,(N,1));rt=10*rng.uniform(.99,1.01,(N,1))
                ref=vcc*rb/(rb+rt)
                bias0=[30,100,20000][var]
                ref-=len(I)*bias0*(rb*rt/(rb+rt))*.001 # all input currents leaving divider
                c1=c+rand(-.05,.05)*cm+rand(-6,12)
                r=R*np.exp(rand(-math.log(2),math.log(2)))
                off=np.clip(rng.normal(0,3,shape),-15,15) if not var else rand(-15 if var==1 else -22,15 if var==1 else 22)
                h=rand(12,22);loss=bias0+[1,50,900][var]+rand(0,[18,100,500][var])
                I1=I*L*rand(.78,1.15)*rng.uniform(.75,1.05,(N,1))
                f,st=oscillator(I1,c1,r,vthr=ref,loss=loss,offset=off,td=rand(60,240)*1e-6,injection=rand(-3,1),h=h,ron=325)
                arr=f.mean(1)
                corn.append(dict(code=code,cloud=name,lux=L,boards=N,meanHz_p05=np.percentile(arr,5),meanHz_p50=np.median(arr),meanHz_p95=np.percentile(arr,95),edgeHz_p05=np.percentile(f[:,edge],5),edgeHz_p50=np.median(f[:,edge]),inactive_pct=100*(f==0).mean(),low_trip_le0_pct=100*(ref+off-h/2<=0).mean(),full_interval_100_pct=100*np.clip(f*.1-1,0,1).mean(),full_interval_500_pct=100*np.clip(f*.5-1,0,1).mean(),untrimmed_spatial_cv_pct=100*np.median(f.std(1)/np.maximum(.01,arr))))
        offsets=[(0,0),(.1,.1),(.2,.2),(.3,.3),(.5,0)]
        for xy,step,tau in product(offsets,([1.40,1.55,1.7] if hd=='P16' else [None]),([-.5,0,.5] if opt in ('hole','fan') else [0])):
            p2=(p[0]+tau,*p[1:])
            if opt=='fan':p2=p2[:3]+(p[3]*p[0]/p2[0],p[4]*p[0]/p2[0])
            s,bb,w=rays(code,10,offset=xy,pitch=(step,step) if step else None,params=p2)
            for fac in (1.,.65):
                J=light(code,100,.18,optical=(s,bb,w*fac))
                optics.append(dict(code=code,offset_X_mm=xy[0],offset_Y_mm=xy[1],pitch_PIN_mm=step,depth_error_mm=tau,relative_transmission=fac,minimum_fraction_geometrically_in_circle=(w>0).mean(1).min(),corner_factor=w.mean(1).min()*fac,corner_over_best=w.mean(1).min()/w.mean(1).max(),minimum_Hz_100lux=rate(code,J).min(),best_Hz_100lux=rate(code,J).max()))
    for voltage,shunt,cm in product([0,10,50,100,200,300,500,800,1000],[None,51],[470,1000,2200]):
        # Norton equivalent of Vinj through Rseries. The whole network also loads the node.
        r=1/(.01+(1/shunt if shunt else 0))
        c=cm+75+par
        f=oscillator(voltage*10,c,r)[0]
        low=[];high=[]
        for rs,rr,off,g,leak,delta in product([95,105],([shunt*.95,shunt*1.05] if shunt else [None]),[-15,15],[.95,1.05],[0,160],[-2,2]):
            z=1/(1/rs+(1/rr if rr else 0))
            ff=oscillator(voltage/rs*1000,c*g,z,offset=off,loss=leak,vthr=vref+delta)[0]
            low.append(ff)
        fixtures.append(dict(Vinj_mV=voltage,Rsh_Mohm=shunt or 'DNP',Cext_pF=cm,total_C_pF=c,Norton_pA=10*voltage,I_at_hi_pA=10*(voltage-vref-hyst/2),Rnet_Mohm=r,nominal_Hz=f,low_Hz=min(low),high_Hz=max(low),Hz_no_injection=oscillator(voltage*10,c,r,injection=0)[0]))
    for key,arr in zip(['sensitivity','uncertainty','nonlinear','optics_tolerance','fixture'],[rows,corn,small,optics,fixtures]):save(key,arr)
if __name__=='__main__':
    trials(measured());sensitivities()

