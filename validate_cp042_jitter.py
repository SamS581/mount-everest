#!/usr/bin/env python3
"""Exact four-sample native presentation; sample averaging of actual
tonemapped output in presumed display sRGB linear light, not photo truth."""
from pathlib import Path
import json,hashlib
from PIL import Image,ImageDraw
import numpy as np
p=Path(__file__).parent;d=p/'data'
def img(f):return np.asarray(Image.open(p/f),dtype=np.float32)
def sha(f):return hashlib.sha256((p/f).read_bytes()).hexdigest()
def lin(x):x=x/255;return np.where(x<=.04045,x/12.92,((x+.055)/1.055)**2.4)
def srgb(x):return np.clip(np.where(x<=.0031308,12.92*x,1.055*x**(1/2.4)-.055),0,1)*255
def stat(a,b,m):
 x=abs(a-b)[m];return {'mean_abs_channel':float(x.mean()),'p95_abs_channel':float(np.percentile(x,95)),'rmse':float(np.sqrt(np.mean(x*x)))}
for k in range(4):
 r=json.load(open(p/f'egl-cp042-jitter-{k}-report.json'));assert len(r['actualRenders'])==4 and all(a['glError']==0 for a in r['actualRenders'])
rows=[];pairs=[];masks=[];residuals=[];images=[]
for i,j in enumerate([2,10,6,11],1):
 orig=f'egl-cp041-curved-view-{j}.png';hi=f'egl-cp042-hires-view-{i}.png';B=img(orig);R=srgb(lin(img(hi)).reshape(450,2,800,2,3).mean((1,3)))
 files=[f'egl-cp042-jitter-{k}-view-{i}.png' for k in range(4)]
 A=srgb(np.mean([lin(img(f)) for f in files],axis=0))
 name=f'cp042-jitter-averaged-view-{i}.png';Image.fromarray(np.round(A).astype(np.uint8)).save(p/name)
 m0=img(f'egl-cp042-distance-mask-view-{i}.png')[:,:,0]>0;m=m0.copy()
 for dx,dy in [(2,0),(-2,0),(0,2),(0,-2),(1,1),(-1,-1),(1,-1),(-1,1)]:m&=np.roll(np.roll(m0,dy,axis=0),dx,axis=1)
 m[:2]=m[-2:]=False;m[:,:2]=m[:,-2:]=False
 masks.append(m);residuals.append((B-R,A-R));images.append((B,R,A));a,b=stat(B,R,m),stat(A,R,m)
 rows.append({'view':i,'prior_view':j,'interior_pixel_count':int(m.sum()),'prior_residual':a,'jitter_average_residual':b,'sample_alias_mae_reduction_percent':100*(1-b['mean_abs_channel']/a['mean_abs_channel']),'previous_raw_sha256':sha(orig),'independent_2x_reference_raw_sha256':sha(hi),'actual_sample_raw_hashes':[sha(f) for f in files],'average_raw_sha256':sha(name)})
 print(i,a,b,'reduction',rows[-1]['sample_alias_mae_reduction_percent'])
for i,j in [(0,1),(2,3)]:
 m=masks[i]&masks[j];a=stat(residuals[i][0],residuals[j][0],m);b=stat(residuals[i][1],residuals[j][1],m)
 pairs.append({'views':[i+1,j+1],'interior_intersection':int(m.sum()),'baseline_translated_residual_change':a,'jitter_translated_residual_change':b,'reduction_percent':100*(1-b['mean_abs_channel']/a['mean_abs_channel'])})
 print('paired',pairs[-1])
rep={'scope':'Native four actual quarter-pixel projection sample output, exact original CP041 shader, geometry, lighting, sky, source maps. Averaging presumed display sRGB in linear light after tone mapped output; independent original 2x native sampling reference, not photographic error, hardware FPS, real browser or present terrain conditions.','rows':rows,'pairs':pairs}
(d/'cp042-jitter-validation.json').write_text(json.dumps(rep,indent=2)+'\n')
canvas=Image.new('RGB',(1200,4*250),(18,18,18));draw=ImageDraw.Draw(canvas)
for i,items in enumerate(images):
 for j,(a,title) in enumerate(zip(items,['Original 800×450','Actual 2x downsample reference','Four jitter samples'])):
  im=Image.fromarray(np.round(a).astype(np.uint8)).resize((400,225));x=j*400;y=i*250;canvas.paste(im,(x,y+22));draw.text((x+6,y+4),f'{title} | frozen view {i+1}',fill='white')
canvas.save(p/'proof/CP042-jitter-matched-comparison.jpg',quality=94)
# Actual 1:1 valley crop.
canvas=Image.new('RGB',(1000,3*250),(18,18,18));draw=ImageDraw.Draw(canvas)
for j,(a,title) in enumerate(zip(images[2],['Original','2x reference','Four actual jitter samples'])):
 im=Image.fromarray(np.round(a).astype(np.uint8)).crop((0,180,800,400));canvas.paste(im,(0,j*250+22));draw.text((5,j*250+4),title,fill='white')
canvas.save(p/'proof/CP042-jitter-detail-crop.jpg',quality=94)
