"""Extract a small set of *proxy* poses from COCO 2017 polygon annotations.
Usage: python scripts/people.py /path/to/annotations_trainval2017.zip
No photographs or identities are used. This regenerates data/people.npz.
"""
import json, zipfile, hashlib, csv, sys, itertools, random
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from collections import Counter,defaultdict
BASE=Path(__file__).resolve().parents[1]
LABELS=['stand','arms wide','both up','sit-like']
SHA='113a836d90195ee1f884e704da6304dfaaecff1f023f49b6ca93c4aaae470268'
def candidate(a,im):
    if a['num_keypoints']<12 or a['iscrowd'] or not isinstance(a['segmentation'],list): return
    x,y,w,h=a['bbox']
    if h<95 or min(x,y,im['width']-w-x,im['height']-h-y)<1.5: return
    p=np.reshape(a['keypoints'],(-1,3)).astype(float)
    # Use labelled joints (v>0). Wrists have to be visible for arm poses.
    if np.min(p[[5,6,11,12,13,14,15,16],2])<1: return
    sh,hip,kn,an=[p[i:i+2,:2] for i in (5,11,13,15)]
    center=hip.mean(0)
    t=center[1]-sh[:,1].mean()
    if t<25 or abs(center[0]-sh[:,0].mean())>.58*t or h/t<1.88 or h/t>5: return
    tibia=(an[:,1]-kn[:,1])/t
    thigh=(kn[:,1]-hip[:,1])/t
    if np.min(tibia)<.31: return
    # Foreshortened thighs while the shins stay vertical are a sitting proxy.
    if np.max(thigh)<.50 and np.min(thigh)>-.45 and tibia.mean()>.50 and h/t<3.25:
        k=3
    elif np.min(thigh)>.50 and thigh.mean()>.60 and tibia.mean()>.50 and np.min(p[9:11,2])==2:
        wrist=p[9:11,:2]
        dy=(wrist[:,1]-sh[:,1])/t
        spread=abs(wrist[1,0]-wrist[0,0])/t
        if dy.min()>.62 and spread<1.52: k=0
        elif spread>1.82 and np.max(abs(dy))<.55 and abs(dy[0]-dy[1])<.75: k=1
        elif dy.max()<-.51 and dy.mean()<-.72: k=2
        else:return
    else:return
    if w/t>4.4:return
    return k,(t,center[0],float(max(an[:,1])))
def collect(src):
    with open(src,'rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()==SHA
    pool=defaultdict(list)
    with zipfile.ZipFile(src) as z:
        for split in ('train','val'):
            doc=json.load(z.open(f'annotations/person_keypoints_{split}2017.json'))
            ims={im['id']:im for im in doc['images']}
            for a in doc['annotations']:
                r=candidate(a,ims[a['image_id']])
                if r is not None:pool[r[0]].append((a,r[1],split))
            del doc,ims
    print('passing', [len(pool[i]) for i in range(4)])
    seen=set();rng=random.Random(6139)
    eligible=defaultdict(list)
    for k in sorted(pool,key=lambda k:len(pool[k])):
        rng.shuffle(pool[k])
        for a,geo,s in pool[k]:
            if a['image_id'] in seen:continue
            seen.add(a['image_id'])
            eligible[k].append((a,geo,s))
    print('disjoint', [len(eligible[i]) for i in range(4)])
    # Fixed-size raster in 5x5 torso lengths. Ankles define height datum.
    n=min(400,min(len(eligible[i]) for i in range(4)))
    assert n>=12
    masks=[];manifest=[]
    for k in range(4):
        for j,(a,(t,xc,bottom),s) in enumerate(eligible[k][:n]):
            im=Image.new('1',(256,256)); dr=ImageDraw.Draw(im)
            for poly in a['segmentation']:
                coords=(np.array(poly).reshape(-1,2)-[xc,bottom])*(50/t)+[128,240]
                dr.polygon([tuple(q) for q in coords],fill=1)
            masks.append(np.packbits(np.asarray(im),axis=1))
            manifest.append((len(masks)-1,k,LABELS[k],a['image_id'],a['id'],s,round(t,3),j%5))
    np.savez_compressed(BASE/'data/people.npz',packed=np.stack(masks),labels=np.repeat(np.arange(4),n),folds=np.tile(np.arange(n)%5,4))
    with (BASE/'data/people.csv').open('w') as f:
        wr=csv.writer(f);wr.writerow('index class_id proxy_label image_id annotation_id COCO_partition torso_px fold'.split());wr.writerows(manifest)
    print('retained',4*n)
if __name__=='__main__':collect(sys.argv[1])
