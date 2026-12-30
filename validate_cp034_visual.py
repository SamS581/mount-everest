#!/usr/bin/env python3
from pathlib import Path
import hashlib,json,numpy as np
from PIL import Image,ImageDraw
p=Path(__file__).parent;h=lambda x:hashlib.sha256(x.read_bytes()).hexdigest()
rows=[]
for scope,count in [('',4),('-vista',2),('-moraine',5),('-mountain-pair',2)]:
 for n in range(1,count+1):
  old=(p if scope=='-mountain-pair' else p/'proof')/f'egl-cp032-nepal{scope}-view-{n}.png';new=p/f'egl-cp034-pleiades{scope}-view-{n}.png'
  a,b=[np.asarray(Image.open(x).convert('RGB'),dtype=np.int16) for x in [old,new]];d=np.abs(a-b)
  rows.append({'scope':scope or 'general','view':n,'baseline_sha256':h(old),'candidate_sha256':h(new),'pixel_identical':bool(np.array_equal(a,b)),'mean_abs_RGB_255':float(d.mean()),'fraction_any_channel_delta_gt5':float((d.max(axis=2)>5).mean())})
assert h(p/'egl-cp032-nepal-mountain-pair-view-1.png')==h(p/'proof/egl-cp032-nepal-view-3.png')
assert h(p/'egl-cp034-pleiades-mountain-pair-view-1.png')==h(p/'egl-cp034-pleiades-view-3.png')
for name,scope,ns in [('moraine-fixed-translated','-moraine',[1,2]),('moraine-turned-translated','-moraine',[4,5]),('western-fixed-translated','-vista',[1,2]),('mountain-fixed-translated','-mountain-pair',[1,2])]:
 i0=Image.open(p/f'egl-cp034-pleiades{scope}-view-{ns[0]}.png');w,h0=i0.size
 out=Image.new('RGB',(2*w,2*(h0+30)),(17,19,25));dr=ImageDraw.Draw(out)
 for j,n in enumerate(ns):
  for i,(title,file) in enumerate([('Prior CP032 dated study',(p if scope=='-mountain-pair' else p/'proof')/f'egl-cp032-nepal{scope}-view-{n}.png'),('CP034 March2017 local source',p/f'egl-cp034-pleiades{scope}-view-{n}.png')]):
   x=i*w;y=j*(h0+30);dr.text((x+10,y+6),f'{title}, actual view {n}',fill='white');out.paste(Image.open(file),(x,y+26))
 out.save(p/'proof'/f'CP034-{name}-comparison.jpg',quality=93)
checks={x:h(p/x) for x in ['cp027-restored-cp019.html','everest-cp022.html','cp027-restored-historic.html','everest-cp022-update.zip','cp032-nepal-vb.bin','cp032-nepal-idx.bin','cp032-nepal-color.bin']}
report={'scope':'optional local March2017 native source geometry and translated mountain view; all earlier selected packages retained','actual_views':rows,'prior_exact_package_and_geometry_sha256':checks}
(p/'data/cp034-visual-validation.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
