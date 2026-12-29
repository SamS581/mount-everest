#!/usr/bin/env python3
"""Compare fixed-camera native EGL outputs; no pose or photo warping.
Pass an existing CP006 raw-frame folder when recreating the exact benchmark.
Source photo selection/reserved marks are within one photo, not independent photos.
"""
from pathlib import Path
import sys,json,hashlib,shutil
import numpy as np
from PIL import Image,ImageDraw
R=Path(__file__).parent;old=Path(sys.argv[1]);P=R/'proof'
marks=json.loads((R/'data/scenic-vista-report.json').read_text())
def read(p):return np.asarray(Image.open(p).convert('RGB')).astype(float)
def ridge(a):
 sky=(a[:,:,2]-a[:,:,0]>25)&(a[:,:,2]-a[:,:,1]>13)&(a[:,:,0]<100)
 return np.argmax(~sky,axis=0)
def summary(a,b):
 d=np.abs(a-b);return dict(mean_abs_RGB=float(d.mean()),changed_pixels=int(np.count_nonzero(np.any(d>0,axis=2))),p99=float(np.quantile(d,.99)))
def fit(a):
 contour=ridge(a);out={}
 for k in ('selection_ridge_marks_in_800x565','reserved_ridge_marks_in_800x565'):
  p=np.asarray(marks[k]);res=contour[p[:,0].astype(int).clip(0,799)]-p[:,1];out[k]={'count':len(res),'RMS_px':float(np.sqrt(np.mean(res*res))),'MAE_px':float(np.mean(np.abs(res)))}
 return out
report={'scope':'Actual prior and current native GLES3 fixed-pose pixels. Sky-color contour is a visual diagnostic, not calibrated geographical accuracy. Same reference photo includes reserved marks. No browser or real climbing verification.','sibling_comparisons':{},'vista_comparisons':{},'raw_sha256':{}}
for prefix,n in [('vista',2),('vista-wide',2),('',4)]:
 for i in range(1,n+1):
  key=(prefix+'-' if prefix else '')+'view-'+str(i)
  a=old/f'egl-cp006-{key}.png';b=R/f'egl-cp008-{key}.png'
  aa,bb=read(a),read(b);v=summary(aa,bb)
  sub=report['vista_comparisons'] if prefix else report['sibling_comparisons'];sub[key]=v
  if prefix=='vista' and i==1:v['prior_ridge']=fit(aa);v['candidate_ridge']=fit(bb)
  if prefix=='vista' or (prefix=='vista-wide' and i==1) or (not prefix and i==3):
   for label,path in [('prior',a),('candidate',b)]:
    dest=P/f'CP008-{label}-{key}.png';shutil.copyfile(path,dest);report['raw_sha256'][dest.name]=hashlib.sha256(dest.read_bytes()).hexdigest()
# Labeled summary grid, unchanged raw images preserved separately.
keys=['vista-view-1','vista-view-2','view-3'];w=560;hy=[396,396,315];canvas=Image.new('RGB',(w*2,sum(hy)+3*24+75),(16,20,27));d=ImageDraw.Draw(canvas);y=0
for key,h in zip(keys,hy):
 d.text((9,y+5),'CP006 physical source terrain | '+key,fill='white');d.text((w+9,y+5),'CP008 source DSM + material | '+key,fill='white')
 for x,label in [(0,'prior'),(w,'candidate')]:canvas.paste(Image.open(P/f'CP008-{label}-{key}.png').resize((w,h),Image.Resampling.LANCZOS),(x,y+24))
 y+=h+24
d.text((8,y+3),'Produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018',fill='white')
d.text((8,y+18),'provided under COPERNICUS by the European Union and ESA; all rights reserved.',fill='white')
d.text((8,y+33),'The organisations in charge of the Copernicus programme by law or by delegation do not incur any liability for any use of the Copernicus WorldDEM-30.',fill='white')
d.text((8,y+48),'Contains modified Copernicus Sentinel data 2024. Actual fixed 3D renders, not photographs or present conditions.',fill='white')
canvas.save(P/'CP008-fixed-and-translated.jpg',quality=91)
(R/'cp008-render-validation.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
