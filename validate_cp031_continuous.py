#!/usr/bin/env python3
from pathlib import Path
import hashlib,json,numpy as np
from PIL import Image,ImageDraw
root=Path(__file__).parent
h=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
rows=[]
for scope,count in [('',4),('-vista',2),('-moraine',5)]:
    for n in range(1,count+1):
        old=root/'proof'/f'egl-cp022-day{scope}-view-{n}.png'
        if scope=='-vista':old=root/'proof'/f'egl-cp022-selected{scope}-view-{n}.png'
        # Scoped daytime template uses old vista branch. CP022 selected is exact.
        new=root/f'egl-cp031-continuous{scope}-view-{n}.png'
        a,b=(np.asarray(Image.open(x).convert('RGB'),dtype=np.int16) for x in [old,new])
        d=np.abs(a-b)
        rows.append({'scope':scope or 'general','view':n,'baseline_sha256':h(old),'candidate_sha256':h(new),'pixel_identical':bool(np.array_equal(a,b)),'mean_absolute_RGB_255':float(d.mean()),'fraction_pixel_max_delta_gt5':float((d.max(axis=2)>5).mean())})
        if scope!='-moraine': assert not d.any(),(scope,n,float(d.mean()))
for name,ns in [('fixed-translated',[1,2]),('turned-translated',[4,5])]:
    out=Image.new('RGB',(1600,960),(15,16,18));draw=ImageDraw.Draw(out)
    for j,n in enumerate(ns):
        for i,(tag,p) in enumerate([('Selected CP022',root/'proof'/f'egl-cp022-day-moraine-view-{n}.png'),('CP031 candidate, rejected',root/f'egl-cp031-continuous-moraine-view-{n}.png')]):
            x=i*800;y=j*480;out.paste(Image.open(p),(x,y+26));draw.text((x+10,y+6),f'{tag} / view {n}',fill='white')
    out.save(root/'proof'/f'CP031-{name}-comparison.jpg',quality=91)
checks={}
for file in ['cp027-restored-cp019.html','everest-cp022.html','cp027-restored-historic.html','everest-cp022-update.zip','mesh-vb.bin','mesh-idx.bin','scan-color.bin']:
    checks[file]={'sha256':h(root/file),'bytes':(root/file).stat().st_size}
report={'selection':'rejected; modern CP022/CP019 retained', 'actual_views':rows,'exact_geometry_and_packages':checks,'limitation':'Actual native EGL; material mip-filtered at physical scale, middle distance visibly more homogeneous and softer; no gain. No browser or real-world terrain/access claims.'}
(root/'data/cp031-visual-validation.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
