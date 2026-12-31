"""LED modulation, step recovery, cold start and host energy limits."""
import subprocess,tempfile,math
from itertools import product
from model import *
def ripple():
    inputs=[];key=[]
    for code,L in product(designs,[100,300,500]):
        I=light(code,L,.18);c,r=settings(code)
        for point,value in [('edge',I.min()),('inner',I.max())]:
            for f,d in [(0,0),(100,.30),(120,.30),(100,.90),(120,.90)]:
                for j in range(24 if d else 1):
                    key.append((code,L,point,f,d))
                    inputs.append((value,c,r,vref+hyst/2,bias,qinj,dead,f,d,2*math.pi*j/24))
    with tempfile.TemporaryDirectory() as tmp:
        exe=Path(tmp)/'periodic'
        subprocess.run(['c++','-O3','-std=c++17',str(BASE/'scripts/modulation.cpp'),'-o',str(exe)],check=True)
        res=subprocess.check_output([str(exe)],input=''.join(' '.join(map(str,k))+'\n' for k in inputs),text=True).splitlines()
    assert len(res)==len(key)
    runs={};events=[]
    for (code,L,pos,f,d),rr,args in zip(key,res,inputs):
        tt=np.fromstring(rr,sep=' ');events1=tt[1:];assert tt[0]==len(events1)
        hz=float(rate(code,args[0]))
        if not d:
            if len(events1)>1:assert abs(1/np.diff(events1).mean()-hz)<.0001
        for T in [.1,.25,.5]:
            series=events1[events1<T];n=len(series)
            est=(n-1)/np.ptp(series) if n>=2 else n/T
            runs.setdefault((code,L,pos,f,d,T),[]).append((n,n/T,est,hz))
        if L==300 and f in (0,100,120) and args[-1]==0:
            for j,t in enumerate(events1):
                events.append(dict(code=code,LED_lux=L,position=pos,frequency=f,modulation=d,phase_rad=0,index=j+1,t_ms=t*1e3,prev_Hz=(1/(t-events1[j-1]) if j else '')))
    rows=[]
    for (code,L,pos,f,d,T),vals in runs.items():
        nt,count,est,hz=np.array(vals).T
        rows.append(dict(code=code,LED_lux=L,reflectance=.18,position=pos,LED_Hz=f,depth=d,phases=len(nt),window_ms=round(T*1000),dc_Hz=hz[0],minimum_count=int(nt.min()),maximum_count=int(nt.max()),probability_interval=(nt>=2).mean(),mean_timing_Hz=est.mean(),mean_abs_count_error_Hz=abs(count-hz).mean(),mean_abs_timing_error_Hz=abs(est-hz).mean(),max_abs_timing_error_Hz=abs(est-hz).max(),p95_relative_error_pct=100*np.percentile(abs(est-hz),95)/hz[0] if hz[0] else ''))
    save('flicker',rows);save('flicker_events',events)
def step():
    rows=[];dt=[]
    for code in designs:
        c,r=settings(code);hi=vref+hyst/2;lo=vref-hyst/2;tau=c*r*1e-6
        ilight=light(code,1,1)
        for pos,i in [('inner',ilight.max()),('edge',ilight.min())]:
            for lp,rp,target_l,target_rho in [(500,.8,100,.18),(500,.8,100,.05),(300,.30,100,.30),(1e4,.8,100,.18),(300,.30,0,.0),(100,.05,500,.18),(0,0,100,.18),(0,0,300,.18)]:
                pre=i*lp*rp;post=i*target_l*target_rho
                fp=float(rate(code,pre));ft=float(rate(code,post))
                eq=(pre-bias)*r*.001;eq2=(post-bias)*r*.001
                if fp>0:
                    # Output may already be scheduled by propagation delay at the step.
                    phase=(np.arange(1000)+.5)/(1000*fp)
                    init=max(pre-bias,0)*300e-9+1000*qinj/c
                    base=eq+(init-eq)*np.exp(-phase/tau)
                    queued=(phase>=1/fp-dead)
                    base[queued]=max(post-bias,0)*300e-9+1000*qinj/c
                    wait=np.where(queued,1/fp-phase,0)
                else:
                    # Hold old light for 500 ms from zero. Negative excursions violate
                    # the switch's recommended conditions, so also give a zero-start result.
                    base=np.array([eq*(1-np.exp(-.5/tau))]);wait=np.array([0.]);queued=np.array([False])
                first=np.full_like(base,np.inf)
                if ft>0:first=wait+tau*np.log((eq2-base)/(eq2-hi))+dead/2
                blank=oscillator(post,c,r,first=True)[0]
                rows.append(dict(code=code,position=pos,from_lux=lp,from_rho=rp,to_lux=target_l,to_rho=target_rho,prior_Hz=fp,after_Hz=ft,scheduled_or_reset_pct=100*queued.mean(),min_V_at_step_mV=base.min(),max_V_at_step_mV=base.max(),steady_decay_tau_ms=tau*1e3,time_to_1pct_of_excess_ms=1e3*tau*math.log(100),first_unqueued_best_ms=1e3*first.min(),first_unqueued_worst_ms=1e3*first.max(),fresh_complete_interval_worst_ms=1e3*(first.max()+1/ft) if ft else np.inf,from_0mV_ms=1e3/blank if blank else np.inf,model_caution=int(min(base)<0 or (hi+pre*1000*dead*.5/c)>100)))
            for L,rho in product([100,300,500],[.05,.18,.8]):
                # Component value search by a minimum number of expected pulses.
                I=i*L*rho
                for cm in [220,470,1000,2200,10000]:
                    f=rate(code,I,cm=cm)
                    dt.append(dict(code=code,pos=pos,lux=L,rho=rho,Cm_pF=cm,I_pA=I,Hz=f,two_spikes_ms=2e3/f if f else np.inf,expected_count_100=.1*f,expected_count_250=.25*f,expected_count_500=.5*f))
    save('steps',rows);save('windows',dt)
def budget():
    cold=[];power_rows=[];req=[]
    for n in [16,24]:
        for Cbulk in [0,10,20]:
            uF=Cbulk+.2*n+.1
            for cap in [0,10,47,100]:
                for eta in [.60,.75,.90]:
                    # Reservoir is on the regulated side if added to local bulk. No rectifier in CAD.
                    c=uF+cap;ej=.5*c*1.2**2
                    idle=power(np.zeros(n))
                    left=(49-2)*eta-idle
                    cold.append(dict(fitted=n,bulk_uF=Cbulk,bypass_and_ref_uF=.2*n+.1,extra_storage_uF=cap,rail_uF=c,eff=eta,nominal_uJ=ej,net_start_budget_uW=left,cold_start_est_ms=1000*ej/left,wait5tau_add_ms=1e3*5*.1*10*.3/(10+.3),usable_1236_to_1164_uJ=.5*c*(1.236**2-1.164**2),hold_32uW_ms=.5*c*(1.236**2-1.164**2)*1000/32,max_startup_at_49uW_1V2_uA=(49-2)*eta/1.2))
    for code in designs:
        for L,rho in [(0,.18),(100,.18),(300,.18),(500,.18),(500,.8),(1e3,.8),(1e4,.8),(1e5,.8)]:
            freq=rate(code,light(code,L,rho))
            m=len(freq);q=power(freq*0);rate_sum=freq.sum()
            # Assumed host has 30 uW total available on rail (acquisition, compute and RFID combined).
            for t in [.1,.25,.5]:
                rail=power(freq,load_pF=12)
                ht=(49-2)*.75-rail
                usable=ht*t
                for wake in [.5,2.0,5.0]:
                    for fixed in [0,10,20]:
                        after=usable-fixed*t-wake
                        power_rows.append(dict(code=code,window_ms=round(1000*t),lux=L,rho=rho,captured_events=rate_sum*t,available_host_rail_uW=ht,host_budget_uJ=usable,radio_and_idle_rail_uW=fixed,per_window_wake_compute_tx_uJ=wake,left_for_event_processing_uJ=after,allowed_event_nJ=1e3*after/(t*rate_sum) if rate_sum else '',sufficient_before_events=int(after>=0)))
            for eff,oh,host in [(.75,2,0),(.75,2,15),(.75,2,30),(.60,4,30),(.90,1,30)]:
                ramp=(49-oh)*eff-host-q
                maxevent=ramp*1e6/rate_sum-12*1.2**2 if rate_sum else None
                ri=power(freq,load_pF=12)
                req.append(dict(code=code,lux=L,rho=rho,eff=eff,overhead_DC_uW=oh,host_rail_uW=host,static_sensor_uW=q,events_per_s=rate_sum,allowed_internal_pJ_event=maxevent,allowed_rate_at250pJ=ramp*1e6/(250+12*1.2**2),input_DC_uW=(ri+host)/eff+oh,required_RF_at30pct_uW=((ri+host)/eff+oh)/.3,required_RF_at50pct_uW=((ri+host)/eff+oh)/.5,margin_DC_uW=49-oh-(ri+host)/eff))
    save('startup',cold);save('acquisition_budget',power_rows);save('rf_requirements',req)
if __name__=='__main__':
    ripple();step();budget();print('Time-domain and budget tables completed')
