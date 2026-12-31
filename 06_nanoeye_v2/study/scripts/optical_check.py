"""Mechanical-optical plausibility checks and stack projection.
CAD face in the tables is x right and y down. No supplier STEP for the lensed envelope.
"""
from model import *
from scipy.stats import qmc
from itertools import product
def bundles():
    # Conservative near throat estimate. Exit pupil at f, radius f/2N. A real pupil can differ.
    out=[];focus=[]
    for k,(hd,op,p,cm) in designs.items():
        if not op.startswith('CIL'):continue
        d=details(k);f,fn,circ=p
        die={'S16':.45,'V24':.50,'P16':1.35}[hd];hmin={'S16':.85,'V24':.95,'P16':2.65}[hd]
        sh=3.2 if hd=='P16' else 1.
        for z,off in product([sh,sh+2.,sh+4.],[0.,.1,.2,.3]):
            u=np.clip((z-die)/f,0,1)
            rr=(1-u)*(d['diag_mm']/2+off)+u*f/(2*fn)
            out.append(dict(code=k,z_at_section=z,radial_offset=off,image_radius_mm=d['diag_mm']/2,
            min_throat_diameter_mm=2*rr,circle_spare_radial_mm=d['margin_mm']-off,pass_image_circle=int(d['margin_mm']>=off),
            min_flange_z_mm=hmin,base_gap_mm=sh-hmin))
        for dist,gl,tilt in product([1.,2.,3.,5.,8.,float('inf')],[0.,.3,.8],[0.,1.,2.]):
            q=f*f/(dist*1000-f)
            correction=gl*(1-1/1.5)
            tilt_abs=d['diag_mm']/2*math.tan(math.radians(tilt))
            sample=sh+4
            focus.append(dict(code=k,range_m=dist,cover_mm_assumed=gl,index_assumed=1.5,tilt_deg=tilt,
            conjugate_mm=f+q,extension_vs_infinity_mm=q,extension_deg_at_05mm=q*720,window_correction_mm=correction,
            edge_focus_error_tilt_mm=tilt_abs,blur_at_fixed_infinity_mm=(q+correction+tilt_abs)/fn,
            min_MBFL_for_04_clearance_mm=hmin+.4-die,minimum_MBFL_for_lock_surrogate_mm=sh+2.5-die,
            maximum_MBFL_for_engagement_surrogate_mm=sh+9-die,
            placeholder_MBFL_mm=sample-die,placeholder_front_to_image_mm=sample+17-die))
    save('pupil_screen',out);save('focus',focus)
def lensless():
    # Each ideal ray connects a random location inside a die and a point on its aperture.
    # For a convex rectangular loft, testing both faces bounds the entire path within the loft.
    with (DATA/'channels.csv').open() as f:rows=list(csv.DictReader(f))
    sub=[];other=[];n=4096
    sob=qmc.Sobol(4,seed=613).random_base2(12)-.5
    for k in ['A','C','H']:
        hd,op,(dep,w,h,sx,sy),_=designs[k]
        pts=grid(hd)[1];subrows=[r for r in rows if r['code']==k];root=np.array([[float(r['x_root_mm']),float(r['y_root_mm'])] for r in subrows]);exit=np.array([[float(r['x_exit_mm']),float(r['y_exit_mm'])] for r in subrows])
        height=float(subrows[0]['z_exit_mm'])
        slot=float(subrows[0]['root_mm'])
        for shift,zerr,shrink,angle in [(0.,0.,0.,0.),(.10,0.,0.,0.),(.15,.10,.05,.35),(.20,.15,.1,.7),(.30,.20,.20,1),(.40,-.20,.2,1)]:
            # Common shift in both axes. zerr positive = detector moved toward the front face.
            a=math.radians(angle);rot=np.array([[math.cos(a),math.sin(a)],[-math.sin(a),math.cos(a)]])
            ro=root@rot+[shift,shift];xo=exit@rot+[shift,shift]
            z0=.45+zerr
            u=(1.08-z0)/(height-z0)
            dx=np.array([w,h])-shrink;r=(slot-shrink)/2
            # Local error at the lower face with all-to-all path checks.
            centers=((1-u)*pts[:,None,:]+u*xo[None,:,:]-ro[None,:,:])@rot.T
            reach=((1-u)*1.23*(abs(math.cos(a))+abs(math.sin(a)))+u*dx)/2
            remaining=abs(centers)-reach-r
            offdiag=~np.eye(len(pts),dtype=bool)
            leak=np.max(remaining,axis=2)[offdiag]
            # Approximate illuminated share of each own aperture, with a solid angle weight.
            die=pts[:,None,:]+sob[None,:,:2]*1.23
            tops=xo[:,None,:]+(sob[None,:,2:]*dx)@rot
            zroot=((1-u)*die+u*tops-ro[:,None,:])@rot.T
            inside=(abs(zroot)<=r).all(2)
            slope=(tops-die)/(height-z0)
            frac=dx.prod()/math.pi/(height-z0)**2/(1+(slope**2).sum(2))**2
            signal=(inside*frac).mean(1)
            if shift==0:
                baseline=signal
                assert inside.all() and min(leak)>.1
            sub.append(dict(code=k,offset_each_axis_mm=shift,plane_shift_mm=zerr,opening_loss_mm=shrink,rotation_deg=angle,
                min_ray_fraction=inside.mean(1).min(),lowest_throughput_ratio=min(signal/baseline),max_throughput_ratio=max(signal/baseline),minimum_wrong_path_gap_mm=leak.min(),adjacent_not_excluded=int((leak<=0).sum())))
        # Test directional isolation of the exposed aperture using exact detector-plane rectangles.
        for j in range(len(pts)):
            loc=exit[j];direction=(loc-pts[j])/dep
            other.append(dict(code=k,channel=j+1,tan_x=direction[0],tan_y=direction[1],angle_x_deg=math.degrees(math.atan(direction[0])),angle_y_deg=math.degrees(math.atan(direction[1])),root_margin_mm=float(subrows[j]['extra_each_side_mm']),minimum_clearance_nom_mm=sub[-6]['minimum_wrong_path_gap_mm']))
    save('mask_tolerance',sub);save('mask_axis',other)
if __name__=='__main__':
    bundles();lensless();print('Traced loft limits and first-order lens envelope')
