"""Functional ngspice cross-check with an explicit propagation delay.
This is a behavioral test of the topology and arithmetic. No vendor macromodels.
Requires ngspice command on PATH, or LIBNGSPICE=/path/to/libngspice.*.
"""
from model import *
import ctypes as ct,subprocess,os,sys,re,shutil
folder=BASE/'spice'
def config(code,lux,leak=False,fault=False):
    c,r=settings(code,rsh=.01 if fault else None,lif=100 if leak else None)
    i=light(code,lux,.18).max()
    return c,r,i
def net(c,r,i,end,tag):
    # Feedthrough C emulates a 1.5 pC kick at 1.2 V.
    return f"""NE2 r12 {tag}  topological macro only  no vendor power or delay model
* Optical current is positive INTO the membrane. Supply IQ handled separately.
VDD vdd 0 1.2
VREF vth 0 {vref/1000:.11g}
IPH 0 m {i*1e-12:.12g}
IB m 0 40p
RS m 0 {r*1e6:.12g}
CM m 0 {c-1.25:.6f}p ic=0
CKICK q m 1.25p
* TLV3691 functional Schmitt behavior and lossless matched-delay line
SCOMP vdd state m vth CMP
.model CMP sw(ron=1 roff=1e14 vt=0 vh=8.5m)
Rpull state 0 10Meg
EBUF source 0 state 0 2
Rsource source send 1k
TDELAY send 0 delayed 0 Z0=1k TD=40u
Rterm delayed 0 1k
BOUT d 0 V=min(1.2,max(0,v(delayed)))
Rdrive d q 2k
CQ q 0 15p
RISOL q out 1k
CLOAD out 0 12p
* TMUX1101 surrogate  resistor plus switch
SRESET m drain q 0 SW
.model SW sw(ron=70 roff=1e14 vt=0.6 vh=0.02)
RLIMIT drain 0 220
.options gmin=1e-15 reltol=0.00003 abstol=2e-15 vntol=1e-7 chgtol=1e-17 method=gear
.tran 5u {end:.10g} 0 5u uic
.measure tran peak MAX v(m)
.measure tran low MIN v(m)
.measure tran maximum_out MAX v(out)
.measure tran reset_peak MAX v(drain)
.measure tran tfirst WHEN v(out)=0.6 RISE=1
.measure tran cycle TRIG v(out) VAL=0.6 RISE=2 TARG v(out) VAL=0.6 RISE=3
.measure tran width TRIG v(out) VAL=0.6 RISE=1 TARG v(out) VAL=0.6 FALL=1
.end
"""
class Runner:
    def __init__(self):
        self.lib=None
        if os.getenv('LIBNGSPICE'):
            lib=ct.CDLL(os.environ['LIBNGSPICE']);self.lib=lib
            self.messages=[]
            @ct.CFUNCTYPE(ct.c_int,ct.c_char_p,ct.c_int,ct.c_void_p)
            def display(x,ident,user):
                self.messages.append(x.decode(errors='replace'));return 0
            self.cb=display
            lib.ngSpice_Init.argtypes=[ct.c_void_p]*7
            lib.ngSpice_Command.argtypes=[ct.c_char_p]
            lib.ngSpice_Init(self.cb,None,None,None,None,None,None)
            lib.ngSpice_Command(b'set nomoremode')
            lib.ngSpice_Command(b'set noaskquit')
    def call(self,path):
        if self.lib:
            self.messages=[]
            self.lib.ngSpice_Command(b'destroy all')
            self.lib.ngSpice_Command(('source '+path.name).encode())
            self.lib.ngSpice_Command(b'run')
            out='\n'.join(self.messages)
        else:
            if not shutil.which('ngspice'):raise RuntimeError('Install ngspice or set LIBNGSPICE')
            t=subprocess.run(['ngspice','-b',path.name],capture_output=True,text=True)
            out=t.stdout+'\n'+t.stderr
        return out
def simulate():
    os.chdir(folder)
    m=Runner();results=[]
    for code in designs:
        cases=[('IAF',300),('LIF',300),('IAF',100),('IAF',500)]
        if code in 'EFG':cases.append(('PIN10k',300))
        for model,L in cases:
            tag=f'{code}_{model}_{L}';c,r,i=config(code,L,model=='LIF',model=='PIN10k')
            f=float(oscillator(i,c,r,ron=290)[0]);first=float(oscillator(i,c,r,ron=290,first=True)[0])
            file=folder/(tag+'.cir')
            file.write_text(net(c,r,i,3.32/f if f else .100,tag))
            report=m.call(file)
            if 'timestep too small' in report.lower() or 'aborted' in report.lower():
                print(report[-900:]);raise ValueError(tag)
            values={name:float(v) for name,v in re.findall(r'\b(peak|low|maximum_out|reset_peak|tfirst|cycle|width)\s*=\s*([-+eE.\d]+)',report)}
            if 'maximum_out' not in values or f and 'cycle' not in values:
                print(report[-1200:]);raise RuntimeError('missing measurements '+tag)
            observed=1/values['cycle'] if 'cycle' in values else 0
            rel=100*(observed/f-1) if f else 0
            print(tag,round(f,3),round(observed,3),round(rel,3),flush=True)
            results.append(dict(code=code,mode=model,lux=L,inner_pA=i,calc_Hz=f,ngspice_Hz=observed,error_pct=rel,first_calc_ms=1e3/first if first else '',first_spice_ms=values.get('tfirst',0)*1000 if f else '',width_us=values.get('width',0)*1e6 if f else '',peak_mV=values['peak']*1e3,trough_mV=values['low']*1e3,reset_peak_uA=values['reset_peak']*1e6/220,max_output_V=values['maximum_out']))
            assert abs(rel)<1.0 and (f>0 or values['maximum_out']<.6)
        save('spice',results)
if __name__=='__main__':simulate()

