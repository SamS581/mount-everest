#!/usr/bin/env python3
"""Actual CP008/CP009 native framebuffer comparisons; no photographic fit claim."""
from pathlib import Path
import numpy as np,json,hashlib,shutil
from PIL import Image,ImageDraw
R=Path(__file__).parent;P=R/'proof';B=R/'cp009-baseline'
def read(p):return np.asarray(Image.open(p).convert('RGB')).astype(float)
def summary(a,b):
 d=np.abs(a-b);return dict(mean_abs_RGB=float(d.mean()),changed_pixels=int(np.count_nonzero(np.any(d>0,axis=2))),changed_channel_values=int(np.count_nonzero(d)),maximum=float(d.max()))
out={'scope':'Native GLES3 actual prior and current fixed/translated virtual scene. Camera eye 1.65m above each physical terrain; no independent photographic match or browser runtime claim.','sibling_comparisons':{},'moraine_comparisons':{},'raw_sha256':{}}
for prefix,n in [('',4),('vista-',2)]:
 for i in range(1,n+1):
  key=prefix+'view-'+str(i);out['sibling_comparisons'][key]=summary(read(R/f'egl-cp008-{key}.png'),read(R/f'egl-cp009-{key}.png'))
camera=json.load(open(R/'egl-camera.json'))
for i in range(1,4):
 key=f'moraine-view-{i}';a=B/f'egl-cp009-{key}.png';b=R/f'egl-cp009-{key}.png';v=summary(read(a),read(b));v['before_camera_y_relative_5000m']=camera['moraineBaseline'][i-1]['eye'];v['after_camera_y_relative_5000m']=camera['moraine'][i-1]['eye'];out['moraine_comparisons'][key]=v
 for state,path in [('prior',a),('candidate',b)]:
  dest=P/f'CP009-{state}-{key}.png';shutil.copyfile(path,dest);out['raw_sha256'][dest.name]=hashlib.sha256(dest.read_bytes()).hexdigest()
w,h=560,315;canvas=Image.new('RGB',(w*2,(h+24)*3+76),(16,20,27));d=ImageDraw.Draw(canvas);y=0
for i,label in [(1,'fixed eye-height'),(2,'2m horizontal translation'),(3,'close-downward view')]:
 d.text((9,y+5),'CP008 coarse physical terrain | '+label,fill='white');d.text((w+9,y+5),'CP009 modeled moraine | '+label,fill='white')
 for x,state in [(0,'prior'),(w,'candidate')]:canvas.paste(Image.open(P/f'CP009-{state}-moraine-view-{i}.png').resize((w,h),Image.Resampling.LANCZOS),(x,y+24))
 y+=h+24
d.text((8,y+3),'Produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018',fill='white')
d.text((8,y+18),'provided under COPERNICUS by the European Union and ESA; all rights reserved.',fill='white')
d.text((8,y+33),'The organisations in charge of the Copernicus programme by law or by delegation do not incur any liability for any use of the Copernicus WorldDEM-30.',fill='white')
d.text((8,y+48),'Contains modified Copernicus Sentinel data 2024. Actual world-fixed 3D views; sub-grid relief, stones and ice slabs inferred.',fill='white')
canvas.save(P/'CP009-moraine-fixed-translated.jpg',quality=91)
(R/'cp009-render-validation.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out,indent=2))
