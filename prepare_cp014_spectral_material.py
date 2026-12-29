#!/usr/bin/env python3
"""CP014 bounded autumn Sentinel surface appearance; no ground photo projection.
Source reflectance and snow spectral fraction are approximate, not BRDF or survey.
"""
import json,base64,hashlib,math
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter,map_coordinates
from osgeo import gdal
root=Path(__file__).parent;d=root/'data';gdal.UseExceptions()
lod=json.load(open(d/'lod-report.json'));step=lod['step_m'];prior=json.load(open(d/'west-vista-material.json'));m=json.load(open(d/'west-vista-spectral-acquisition.json'));smeta=json.load(open(d/'cp014-spectral-acquisition.json'));octm=json.load(open(d/'cp014-october-acquisition.json'));stac=json.load(open(d/'satellite-acquisition.json'));stac['dates'].update(json.load(open(d/'west-autumn-source-audit.json')))
# Use source DEM and selected alternate geographic patches; no invented
# CP012/013 near detail. Correct only nominal direct incidence, constrained.
A=np.zeros((1024,1024),float)
for j in range(4):
 for i in range(4):
  im=np.asarray(Image.open(d/'source-cache'/f'12-{3035+i}-{1714+j}.png')).astype(float);A[j*256:(j+1)*256,i*256:(i+1)*256]=im[:,:,0]*256+im[:,:,1]+im[:,:,2]/256-32768
for name in ['mountain-dem','nuptse-dem','glacier-dem']:
 q=json.load(open(d/(name+'.json')));a=np.frombuffer(base64.b64decode(q['b64']),np.uint8).reshape(q['height'],q['width'],5);h=np.ascontiguousarray(a[:,:,:2]).view('<u2').reshape(q['height'],q['width'])*q['height_scale']+q['height_offset'];A[q['R0']:q['R1']+1,q['C0']:q['C1']+1]=h[::q['sub'],::q['sub']]
gy,gx=np.gradient(A,step);L=np.sqrt(1+gx*gx+gy*gy);C,R=m['dem_pixel_center'];win=m['dem_window'];N=m['size'];cc,rr=np.meshgrid(C-win+(np.arange(N)+.5)*2*win/N,R-win+(np.arange(N)+.5)*2*win/N);normal=np.stack([map_coordinates(a,[rr,cc],order=1,mode='nearest') for a in [-gx/L,1/L,-gy/L]],axis=-1)
def sm(a,b,x):t=np.clip((x-a)/(b-a),0,1);return t*t*(3-2*t)
def read(date,band):
 p=d/'satellite-cache'/f'west-vista-{date}-{band}.tif';a=gdal.Open(str(p)).ReadAsArray();return a if band=='scl' else a.astype(float)*.0001-.1
D={}
for date in ['2024-10-28','2024-11-07','2024-11-17']:
 rgb=np.stack([read(date,b) for b in ('red','green','blue')],-1);nir=read(date,'nir');swir=read(date,'swir16');scl=read(date,'scl');green=rgb[:,:,1]
 # Clipped negative dark retrievals are not interpreted as negative physical reflectance.
 a=np.maximum(green,0);b=np.maximum(swir,0);ndsi=(a-b)/np.maximum(a+b,.01)
 eligible=np.isin(scl,[2,4,5,11])&(a+b>.035)&(nir>.025)&np.all(np.isfinite(rgb),axis=-1)
 snow=sm(.10,.55,ndsi); # spectral index mapped to approximate fractional appearance, not measured fractional snow
 # SCL dark category can include non-snow shadows; require positive NIR/visible.
 conf=eligible.astype(float)*sm(.025,.085,nir)*sm(.025,.08,a+b)
 ps=stac['dates'][date]['items'];az,el=np.radians([np.median([f['properties']['view:sun_azimuth'] for f in ps]),np.median([f['properties']['view:sun_elevation'] for f in ps])]);sun=np.array([math.sin(az)*math.cos(el),math.sin(el),-math.cos(az)*math.cos(el)]);cos=np.maximum(0,normal@sun)
 color_ok=eligible&(cos>.23)&(scl!=2)&np.all(rgb>.025,axis=-1)&np.all(rgb<1.5,axis=-1)
 D[date]=dict(rgb=rgb,ndsi=ndsi,snow=snow,conf=conf,cos=cos,sun=sun,color_ok=color_ok,scl=scl)
# Fit robust per-material incidence trend solely on two training dates.
train=[D[x] for x in ['2024-10-28','2024-11-07']];held=D['2024-11-17'];coeff=[]
for cls in [0,1]:
 xs=[];ys=[]
 for q in train:
  use=q['color_ok']&((q['snow']>.8) if cls else (q['snow']<.2));cos=q['cos'];rgb=q['rgb']
  for k in np.arange(.25,.91,.10):
   sel=use&(cos>=k)&(cos<k+.10)
   if sel.sum()>80:xs.append(float(np.median(cos[sel])));ys.append(np.median(rgb[sel],axis=0))
 X=np.stack([xs,np.ones(len(xs))],-1);fit=np.linalg.lstsq(X,np.array(ys),rcond=None)[0];constant=np.clip(fit[1]/np.maximum(fit[0],.01),.12,1.2);coeff.append(constant.tolist())
coeff=np.array(coeff)
for q in D.values():
 f=q['snow'][:,:,None];C=coeff[0]*(1-f)+coeff[1]*f
 # Normalize to a cosine incidence reference of 1. Inferred reflectance, not recovered BRDF.
 q['reflectance']=np.clip(q['rgb']*(1+C)/(q['cos'][:,:,None]+C),.025,1.0)
 q['color_conf']=q['color_ok']*sm(.23,.53,q['cos'])
q0,q1=train;W=q0['conf']+q1['conf'];p=np.where(W>.1,(q0['snow']*q0['conf']+q1['snow']*q1['conf'])/np.maximum(W,.001),.5)
# Autumn scenario selecting a modestly exposed representation rather than
# averaging a transient snowfall blindly; only both confident dates affect it.
co=np.minimum(q0['conf'],q1['conf']);p=p-.30*co*np.abs(q0['snow']-q1['snow'])
# Select color from the closer snow state; use other date only if consistent.
def weight(q):return q['color_conf']*np.exp(-5*np.abs(q['snow']-p))
w0,w1=weight(q0),weight(q1);w=w0+w1;rgb=(q0['reflectance']*w0[:,:,None]+q1['reflectance']*w1[:,:,None])/np.maximum(w[:,:,None],.001)
# Small masked filtering reduces isolated resampling noise; keep source footprint.
known=np.clip(W,0,1);K=gaussian_filter(known,.45);p=gaussian_filter(p*known,.45)/np.maximum(K,.001)
conf=gaussian_filter(w,.42);rgb=np.stack([gaussian_filter(rgb[:,:,j]*w,.42)/np.maximum(conf,.001) for j in range(3)],-1);conf=np.clip(conf,0,1)
def unpack(q):return np.frombuffer(base64.b64decode(q['b64']),np.uint8).reshape(q['height'],q['width'],3)/255.
def pack(a):
 raw=np.ascontiguousarray(np.round(np.clip(a,0,1)*255).astype(np.uint8)).tobytes();return dict(width=a.shape[1],height=a.shape[0],sha256=hashlib.sha256(raw).hexdigest(),b64=base64.b64encode(raw).decode())
oldP=unpack(prior['mask']);oldTint=unpack(prior['tint'])*1.16+.42
sel=(held['conf']>.8)&(K>.8)&(oldP[:,:,1]>.5)
# A later date is a genuine withheld spectral observation, not ground-truth
# fractional snow. Evaluate on the same known support and report exclusions.
classification={'count':int(sel.sum()),'prior_MAE':float(np.abs(oldP[:,:,0]-held['snow'])[sel].mean()),'candidate_MAE':float(np.abs(p-held['snow'])[sel].mean()),'prior_binary_agreement':float(((oldP[:,:,0]>.5)==(held['snow']>.5))[sel].mean()),'candidate_binary_agreement':float(((p>.5)==(held['snow']>.5))[sel].mean())}
# Compare reconstructed physical relative color against withheld source's own
# correction. Baseline reconstructs previously normalized tint using train
# class median (not actual CP011 framebuffer nor true reflectance).
med=[]
for cls in (0,1):
 vals=np.concatenate([q['reflectance'][q['color_ok']&((q['snow']>.8) if cls else (q['snow']<.2))] for q in train]);med.append(np.median(vals,axis=0))
oldRGB=(med[0]*(1-oldP[:,:,0,None])+med[1]*oldP[:,:,0,None])*oldTint
sel=held['color_ok']&(held['color_conf']>.55)&(conf>.55)&(oldP[:,:,2]>.55)&(np.abs(held['snow']-p)<.25)
color={'count':int(sel.sum()),'prior_model_RGB_MAE':float(np.abs(oldRGB-held['reflectance'])[sel].mean()),'candidate_RGB_MAE':float(np.abs(rgb-held['reflectance'])[sel].mean())}
out={**prior,'mask':pack(np.stack([p,K,conf],axis=-1)),'tint':pack(rgb),'encoding':'tint RGB approximate direct-incidence-corrected source reflectance factor, not relative tint'}
(d/'west-spectral-material.json').write_text(json.dumps(out,separators=(',',':'))+'\n');report={'training_dates':['2024-10-28','2024-11-07'],'heldout_date':'2024-11-17','incidence_C_coefficients_train_only':coeff.tolist(),'training_spectral_known_pixels':[int((q['conf']>.8).sum()) for q in train],'training_color_candidate_pixels':int((conf>.55).sum()),'heldout_spectral':classification,'heldout_relative_color':color,'native_source_resolution_m':{'RGB_NIR':10,'SWIR_SCL':20},'resampled_scene_spacing_m':float(2*win*step/N),'limitations':'Historical autumn spectral appearance, approximate fractional index and bounded incidence-corrected reflectance. The same data type at a different date is held out; it is not calibrated ground albedo, current weather, survey, or measured camera-image accuracy.'};(d/'west-spectral-material-report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
# Source comparison maps were not used as screen-facing backgrounds.
from PIL import ImageDraw
canvas=Image.new('RGB',(1024,548),(17,22,27));di=ImageDraw.Draw(canvas)
for j,(a,txt) in enumerate([(oldP[:,:,0],'CP011 earlier snow classification'),(p,'Candidate 2-date spectral estimate')]):canvas.paste(Image.fromarray(np.uint8(np.clip(a,0,1)*255)).convert('RGB'),(512*j,36));di.text((512*j+8,8),txt,fill='white');di.text((512*j+8,22),'Contains modified Copernicus Sentinel data 2024',fill='white')
canvas.save(root/'proof/CP014-snow-spectral-source-comparison.jpg',quality=88)
