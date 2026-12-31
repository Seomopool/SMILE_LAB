"""NanoEye V2 design constants and optical/electrical forward models.
Coordinates are mm, right/down looking into detector from the scene.
API uses pA, pF, mV, MOhm, s and uW unless marked otherwise.
"""
from pathlib import Path
import csv,math
import numpy as np
from scipy.stats import qmc
BASE=Path(__file__).resolve().parents[1]
DATA=BASE/'data'
FIG=BASE/'figures'
RUNS=BASE.parents[1]/'04_nanoeye/runs'
def save(name,rows):
    rows=list(rows)
    with (DATA/(name+'.csv')).open('w',newline='') as f:
        wr=csv.DictWriter(f,fieldnames=list(rows[0]));wr.writeheader();wr.writerows(rows)
# id, detector, rows, pitch pair. P16 die pitch is a scenario, not guaranteed.
heads={'S16':('SFH',4,2.30,2.20),'S24':('SFH',6,3.30,3.30),'P16':('PIN',4,1.55,1.55),'V24':('VEMD',6,2.40,1.50)}
# name -> head, model, [f/N/diameter mm] or [depth/opening width and height/slope steps], external pF.
designs={
 'A':('S16','fan',(7.5,2.65,2.65,.30,.30),1000),
 'B':('S16','CIL081',(8.,2.,12.),1000),
 'C':('S24','fan',(8.,2.9,2.25,.285,.205),1000),
 'D':('V24','CIL081',(8.,2.,12.),470),
 'E':('P16','hole',(5.25,1.65,1.65,0,0),1000),
 'F':('P16','CIL060',(6.,2.8,9.3),1000),
 'G':('P16','CIL081',(8.,2.,12.),1000),
 'H':('S16','fan',(7.5,2.0,2.0,.18,.26),470),
 'I':('S16','fan',(7.5,2.0,2.0,.18,.26),2200),
}
# Effective square for VEMD since true die outline not specified. SFH uses actual dimensions.
sensors={'SFH':(1.51,1.23,13.4,1000.),'VEMD':(.42,.42**.5,7.,1000.),'PIN':(1.96,1.4,75.,50.)}
rails=1.2
vref=1200*300/10300
hyst=17
dead=80e-6
bias=40.
par=20.
qinj=-1.5 # pC sensitivity case from 1 V switch test, not a measurement at reset
WAVELENGTH,VL,B3,D65=np.loadtxt(DATA/'spectra.csv',delimiter=',',skiprows=1).T
# Approximate manual readings of vendor spectral curves. Magnitudes anchored separately.
curves={
 'SFH':([380,400,450,500,535,550,600,650,700,750,800,850,900,950,1000,1050,1100],
        [.22,.30,.48,.57,.63,.66,.72,.77,.83,.89,.93,.97,1,.99,.85,.39,.1],.34/.63),
 'VEMD':([380,400,450,500,550,600,650,700,750,800,850,900,950,1000,1050,1100],
         [.11,.16,.28,.40,.505,.61,.69,.77,.85,.94,.985,1,.95,.74,.31,.10],2.2/10/.42/.95),
 'PIN':([380,400,450,500,550,600,632,650,700,750,800,850,900,950,1000,1050,1100],
        [.196,.22,.26,.30,.337,.368,.39,.40,.425,.45,.47,.49,.505,.515,.46,.24,.10],.35/.39)
}
def conversion(sensor,spectrum='LED',cut=False):
    """pA per direct lux including spectral filter, excluding geometry and scene reflectance."""
    w=WAVELENGTH
    x,y,m=curves[sensor];r=np.interp(w,x,y)*m
    s=B3 if spectrum=='LED' else D65
    # Approx filter transition with half response at 650 nm. NIR not modeled.
    if cut:r*=np.clip((660-w)/20,0,1)
    return sensors[sensor][0]*1e6*np.trapezoid(s*r,w)/(683*np.trapezoid(s*VL,w))
def grid(head,pitch=None):
    det,ny,px,py=heads[head]
    if pitch is not None:px,py=pitch
    idx=np.stack(np.meshgrid(np.arange(4)-1.5,np.arange(ny)-(ny-1)/2),axis=-1).reshape(-1,2)
    xy=idx*[px,py]
    if head=='V24' and pitch is None:xy[:,1]=np.repeat([-3.95,-2.45,-.75,.75,2.45,3.95],4)
    return idx,xy
def rays(code,k=9,offset=(0.,0.),pitch=None,params=None,trans=None,field=.9):
    """Return per-element tangent samples and normalized area-to-hemisphere ratios.
    Sobol points across chip and aperture. Lens model uses a focused image with finite PSF.
    All directions are scene coordinates looking out of the detector with x to board right.
    """
    head,opt,p,_=designs[code]
    if params is not None:p=params
    det=heads[head][0];idx,centers=grid(head,pitch)
    u=qmc.Sobol(4,seed=670).random_base2(k)-.5
    b=centers[:,None,:]+sensors[det][1]*u[None,:,:2]
    if opt in ('fan','hole'):
        depth,ax,ay,dx,dy=p
        a=(centers+idx*[dx*depth,dy*depth]) if opt=='fan' else centers*0
        slope=(a[:,None,:]+offset+u[:,2:]*[ax,ay]-b)/depth
        ratio=ax*ay/(math.pi*depth**2)/(1+(slope**2).sum(2))**2
        # Wall transmission, surfaces and possible scatter. Assumption.
        ratio*=.90 if trans is None else trans
        return slope,b*.001,ratio
    f,num,dia=p
    image=b-offset
    # 80 um full box blur. Depth changes at 1-3 m are small compared with a pixel.
    slope=-(image+.08*u[:,2:])/f
    r2=(image**2).sum(2)
    # illumination rolloff beyond cos^4: 10% extra at image circle
    ratio=(.8 if trans is None else trans)/(4*num**2)/(1+r2/f**2)**2
    ratio*=np.maximum(0,1-(1-field)*r2/(dia/2)**2)*(r2<=(dia/2)**2)
    return slope,b*0,ratio
def light(code,lux=300,rho=.18,spd='LED',optical=None):
    head,opt,_,_=designs[code]
    if optical is None:optical=rays(code)
    return lux*rho*conversion(heads[head][0],spd,opt.startswith('CIL'))*optical[2].mean(1)
def settings(code,cm=None,rsh=None,lif=None,probe=False):
    head,_,_,c0=designs[code];det=heads[head][0]
    if cm is None:cm=c0
    if rsh is None:rsh=sensors[det][3]
    c=cm+par+sensors[det][2]+(12 if probe else 0)
    R=1/(1/rsh+(1/lif if lif else 0)+(.1 if probe else 0))
    return c,R
def oscillator(I,c,R,offset=0.,vthr=vref,loss=bias,injection=qinj,td=dead,h=hyst,ron=300.,first=False):
    """R in Mohm, injection in pC. Zero means quiescent or failed reset (see flags).
    Ohmic shunt accounts for effective small-signal loss. Stress additional nonlinearity separately.
    """
    i=np.asarray(I)-loss
    hi=vthr+offset+h/2;lo=hi-h
    eq=i*R*.001
    clamp=np.maximum(i,0)*ron*1e-9
    init=0. if first else clamp+injection*1000/c
    stuck=clamp>=lo
    active=(eq>hi)&(hi>init)&~stuck
    with np.errstate(divide='ignore',invalid='ignore'):
        t=np.where(active,c*R*1e-6*np.log1p((hi-init)/np.maximum(eq-hi,1e-20)),np.inf)
    return 1/(t+td*(.5 if first else 1)),stuck
def rate(code,I,cm=None,rsh=None,lif=None,probe=False,**kw):
    return oscillator(I,*settings(code,cm,rsh,lif,probe),**kw)[0]
def v1(I):
    # Same mathematical shunt/bias model for comparison, with V1 bench dead-time proxy.
    return oscillator(I,100033.4,1000.,vthr=35.,td=.00185,injection=0)[0]
def power(freq,rails=rails,ev_pJ=250.,quies_nA=81.,load_pF=0,extra=0):
    """Rail power in microwatts for directly reset switch and comparator.
    75 + 1 + 5 nA scenarios, 250pJ/event includes local load and switching uncertainty.
    Last dimension is the number of populated channels.
    """
    f=np.asarray(freq)
    return rails**2/(10.3 if rails<1.5 else 10.2) + f.shape[-1]*quies_nA*rails/1000 + f.sum(axis=-1)*(ev_pJ+load_pF*rails**2)*1e-6 + extra
def source(p,eff=.75,overhead=2.):
    return p/eff+overhead
def details(code):
    head,opt,p,c=designs[code];det,ny,px,py=heads[head]
    area,side,cd,rs=sensors[det];s,b,w=rays(code,12)
    a=np.average(s,axis=1,weights=np.broadcast_to(w[...,None],s.shape))
    corners=tuple(np.ptp(grid(head)[1],axis=0)+side)
    diag=math.hypot(*corners)
    lens=opt.startswith('CIL')
    fov=np.degrees(np.arctan((np.array(corners)/2)/p[0]))*2 if lens else np.degrees(2*np.arctan(np.array([1.5*p[3],(ny-1)*p[4]/2])+0)) if opt=='fan' else np.degrees(2*np.arctan(np.array(corners)/2/p[0]))
    # full width at half max of each marginal of the fan/hole response
    if not lens:
        span=np.array([3*p[3],(ny-1)*p[4]]) if opt=='fan' else np.array([3*px,(ny-1)*py])/p[0]
        fov=np.degrees(2*np.arctan((span+np.maximum(side,p[1:3])/p[0])/2))
    return dict(code=code,head=head,optic=opt,channels=4*ny,pitch_x=px,pitch_y=(py if head!="V24" else "1.5/1.7"),active_mm2=area,fill_pct=100*area/px/(py if head!="V24" else 1.58),diag_mm=diag,margin_mm=(p[2]-diag)/2 if lens else '',horizontal_deg=fov[0],vertical_deg=fov[1],span_x_2m=4*np.tan(np.deg2rad(fov[0]/2)),span_y_2m=4*np.tan(np.deg2rad(fov[1]/2)),peak_throughput=w.mean(1).max(),edge_throughput=w.mean(1).min(),corner_ratio=w.mean(1).min()/w.mean(1).max(),Cm_pF=c,pixel_pF=settings(code)[0],Rsh_Mohm=rs)
if __name__=='__main__':
    save('geometry',[details(code) for code in designs])
    save('responsivity',[dict(detector=d,spectrum=s,IRcut=int(cut),pA_per_direct_lux=conversion(d,s,cut)) for d in sensors for s in ('LED','D65') for cut in (False,True)])
    for i in designs:
        x=light(i)
        print(i, np.round(x[[0,len(x)//2+1]]),np.round(rate(i,x)[[0,len(x)//2+1]],2), round(power(rate(i,x)),3))
