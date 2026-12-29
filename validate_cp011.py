#!/usr/bin/env python3
"""Actual matched native frames, source boundaries, and approximate historic photo color diagnostic."""
from pathlib import Path
import numpy as np,json,hashlib,shutil
from PIL import Image,ImageDraw
R=Path(__file__).parent;P=R/'proof'
def read(p):return np.asarray(Image.open(p).convert('RGB')).astype(float)
def summary(a,b):
 d=np.abs(a-b);return dict(mean_abs_RGB=float(d.mean()),changed_pixels=int(np.count_nonzero(np.any(d>0,axis=2))),changed_channel_values=int(np.count_nonzero(d)),maximum=float(d.max()))
out={'scope':'Actual native EGL matched/translated physical scene; no calibrated camera reconstruction or photographic holdout. Historic reference and seasonal geography differ in date.','siblings':{},'moraine':{},'raw_sha256':{}}
def save(s,p):
 dst=P/s;shutil.copyfile(p,dst);out['raw_sha256'][s]=hashlib.sha256(dst.read_bytes()).hexdigest()
for p,n in [('',4),('vista-',2)]:
 for i in range(1,n+1):
  key=p+'view-'+str(i);a=R/f'egl-cp010-{key}.png';b=R/f'egl-cp011-{key}.png';out['siblings'][key]=summary(read(a),read(b))
  if p:
   save('CP011-prior-'+key+'.png',a);save('CP011-candidate-'+key+'.png',b)
for i in range(1,6):
 key=f'moraine-view-{i}';b=R/f'egl-cp011-{key}.png';save('CP011-candidate-'+key+'.png',b)
 if i<=3:
  a=R/f'egl-cp010-{key}.png';out['moraine'][key]=summary(read(a),read(b));save('CP011-prior-'+key+'.png',a)
 else:out['moraine'][key]={'status':'additional actual turned scene; no same-pose CP010 reference'}
 if i in (1,2,4,5):save('CP011-diagnostic-mask-'+key+'.png',R/f'egl-cp011-context-mask-view-{i}.png')
# Fixed broad low image region on approximate matched 2009 reference, not
# calibrated reprojection, independent photo, or selected metric optimization.
source=np.asarray(Image.open(P/'reference-argen-everest-nuptse.jpg').convert('RGB').resize((800,565))).astype(float)
before=read(R/'egl-cp010-vista-view-1.png');after=read(R/'egl-cp011-vista-view-1.png')
rect=(430,550,180,790);y0,y1,x0,x1=rect
a=before[y0:y1,x0:x1];b=after[y0:y1,x0:x1];t=source[y0:y1,x0:x1]
out['vista_approximate_photo_diagnostic']={'region_y0_y1_x0_x1':rect,'prior_MAE_RGB':float(np.mean(np.abs(a-t))),'candidate_MAE_RGB':float(np.mean(np.abs(b-t))),'prior_mean_RGB':a.mean((0,1)).tolist(),'candidate_mean_RGB':b.mean((0,1)).tolist(),'reference_mean_RGB':t.mean((0,1)).tolist(),'limit':'Broad fixed lower image region of same reference used in CP006 approximate landmark composition. Uncalibrated pose, reference 2009 vs source historical data dates. Not independent accuracy or photoreal score.'}
# Actual native selected and older scene proof, not a generated image.
w,h=640,360;canvas=Image.new('RGB',(w*2,3*(h+23)+76),(16,20,27));d=ImageDraw.Draw(canvas);y=0
for i,label in [(1,'fixed world pose'),(2,'2m horizontal translation')]:
 d.text((9,y+5),'CP010 previous physical scene | '+label,fill='white');d.text((w+9,y+5),'CP011 mapped debris context | '+label,fill='white')
 for x,state in [(0,'prior'),(w,'candidate')]:canvas.paste(Image.open(P/f'CP011-{state}-moraine-view-{i}.png').resize((w,h),Image.Resampling.LANCZOS),(x,y+23))
 y+=h+23
for x,i,label in [(0,4,'Additional turned scene'),(w,5,'Turned scene +2m')]:
 d.text((x+9,y+5),label,fill='white');canvas.paste(Image.open(P/f'CP011-candidate-moraine-view-{i}.png').resize((w,h),Image.Resampling.LANCZOS),(x,y+23))
y+=h+23
credit=['RGI Consortium (2023) CC BY 4.0; Scherler, Wulf & Gorelick (2018), GFZ CC BY 3.0. Contains modified Copernicus Sentinel data 2024.',
'Produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018',
'provided under COPERNICUS by the European Union and ESA; all rights reserved.',
'The organisations in charge of the Copernicus programme by law or by delegation do not incur any liability for any use of the Copernicus WorldDEM-30.']
for i,t in enumerate(credit):d.text((8,y+3+16*i),t,fill='white')
canvas.save(P/'CP011-moraine-context-comparison.jpg',quality=92)
w,h=480,339;canvas=Image.new('RGB',(w*3,h+100),(16,20,27));d=ImageDraw.Draw(canvas)
for x,lab,img in [(0,'Actual 2009 source photograph, resized',Image.fromarray(source.astype(np.uint8))),(w,'CP010 previous actual native 3D',Image.fromarray(before.astype(np.uint8))),(2*w,'CP011 actual native 3D historically mapped debris',Image.fromarray(after.astype(np.uint8)))]:
 d.text((x+9,5),lab,fill='white');canvas.paste(img.resize((w,h),Image.Resampling.LANCZOS),(x,23))
d.text((8,h+27),'Source photograph © Vyacheslav Argenberg / Wikimedia Commons / CC BY 4.0. Photograph is NOT embedded or projected.',fill='white')
for i,t in enumerate(credit):d.text((8,h+43+13*i),t,fill='white')
canvas.save(P/'CP011-western-vista-historical-comparison.jpg',quality=92)
(R/'cp011-render-validation.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out,indent=2))
