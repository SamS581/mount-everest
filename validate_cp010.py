#!/usr/bin/env python3
"""Native raw CP009/CP010 visual comparison; no photographic error benchmark."""
from pathlib import Path
import numpy as np,json,hashlib,shutil
from PIL import Image,ImageDraw
R=Path(__file__).parent;P=R/'proof'
def read(p):return np.asarray(Image.open(p).convert('RGB')).astype(float)
def summary(a,b):
 d=np.abs(a-b);return dict(mean_abs_RGB=float(d.mean()),changed_pixels=int(np.count_nonzero(np.any(d>0,axis=2))),changed_channel_values=int(np.count_nonzero(d)),maximum=float(d.max()))
out={'scope':'Actual fixed-camera native GLES3 previous/new framebuffer comparison, not photographic holdout. Physical eye 1.65m; +2m view follows local surface and absolute camera height may differ slightly. No browser or hardware verification.','siblings':{},'moraine':{},'raw_sha256':{}}
for pre,n in [('',4),('vista-',2)]:
 for i in range(1,n+1):
  key=pre+'view-'+str(i);out['siblings'][key]=summary(read(R/f'egl-cp009-{key}.png'),read(R/f'egl-cp010-{key}.png'))
for i in range(1,4):
 key=f'moraine-view-{i}';a=R/f'egl-cp009-{key}.png';b=R/f'egl-cp010-{key}.png';out['moraine'][key]=summary(read(a),read(b))
 for state,path in [('prior',a),('candidate',b)]:
  dest=P/f'CP010-{state}-{key}.png';shutil.copyfile(path,dest);out['raw_sha256'][dest.name]=hashlib.sha256(dest.read_bytes()).hexdigest()
# Fixed downward view region: high-frequency absolute pixel contrast is a
# texture detail diagnostic, not evidence of actual geographic accuracy.
def contrast(a):
 v=a[235:445,80:720]@np.array([.2126,.7152,.0722])
 return float(np.mean(np.abs(np.diff(v,axis=0)))),float(np.mean(np.abs(np.diff(v,axis=1))))
out['downward_grit_pixel_detail']={'prior_vertical_horizontal':contrast(read(R/'egl-cp009-moraine-view-3.png')),'candidate_vertical_horizontal':contrast(read(R/'egl-cp010-moraine-view-3.png')),'limit':'Mean neighboring luminance differences in one fixed nearfield crop. Material contrast/detail diagnostic, not accuracy or photorealism score.'}
w,h=640,360;canvas=Image.new('RGB',(w*2,3*(h+24)+76),(16,20,27));d=ImageDraw.Draw(canvas);y=0
for i,label in [(1,'fixed eye-height'),(2,'2m horizontal translation'),(3,'close downward view')]:
 d.text((9,y+5),'CP009 previous physical moraine | '+label,fill='white');d.text((w+9,y+5),'CP010 1K CC0 scan + physical grit relief | '+label,fill='white')
 for x,state in [(0,'prior'),(w,'candidate')]:canvas.paste(Image.open(P/f'CP010-{state}-moraine-view-{i}.png').resize((w,h),Image.Resampling.LANCZOS),(x,y+24))
 y+=h+24
d.text((8,y+3),'Produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018',fill='white');d.text((8,y+18),'provided under COPERNICUS by the European Union and ESA; all rights reserved.',fill='white')
d.text((8,y+33),'The organisations in charge of the Copernicus programme by law or by delegation do not incur any liability for any use of the Copernicus WorldDEM-30.',fill='white')
d.text((8,y+48),'Contains modified Copernicus Sentinel data 2024. Actual fixed 3D renders. Rock Ground CC0, Rob Tuytel / Poly Haven; not a local Everest scan.',fill='white')
canvas.save(P/'CP010-grit-fixed-translated.jpg',quality=92)
(R/'cp010-render-validation.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out,indent=2))
