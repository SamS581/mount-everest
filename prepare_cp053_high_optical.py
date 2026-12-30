#!/usr/bin/env /usr/bin/python3
"""Native 10m source contrast, class-separated and shadow class excluded.
Two frozen training dates; wholly later held date never used in output.
Not recovered albedo, local geology, same-date terrain/snow/current conditions."""
from pathlib import Path
import json,hashlib
import numpy as np
from scipy.ndimage import gaussian_filter
from osgeo import gdal
from PIL import Image,ImageDraw
p=Path(__file__).parent;d=p/'data';gdal.UseExceptions()
meta=json.loads((d/'cp053-high-optical-acquisition.json').read_text());N=meta['size'];L=meta['dem_window']*33.74669813433422
dates=['2024-10-28','2024-11-07','2024-11-17']
def sm(a,b,x):
 t=np.clip((x-a)/(b-a),0,1);return t*t*(3-2*t)
def read(date,band):
 f=d/'cp053-optical'/f'{date}-{band}.tif';m=meta['dates'][date]['bands'][band];assert hashlib.sha256(f.read_bytes()).hexdigest()==m['sha256']
 a=gdal.Open(str(f)).ReadAsArray();assert a.shape==(N,N)
 if band=='scl':return a
 rs=m['assets'][0]['raster:bands'][0];assert rs['scale']==.0001 and rs['offset']==-.1 and rs['spatial_resolution']==10
 return a.astype(np.float32)*rs['scale']+rs['offset']
def field(date):
 s=read(date,'scl');g=read(date,'green');n=read(date,'nir');valid=np.isin(s,[5,11])&(g>.025)&(n>.025)&(g<1.55)&(n<1.55)
 G=np.log(np.maximum(.025,g));Q=np.log(np.maximum(.025,n));F=np.zeros_like(G);H=np.zeros_like(Q);C=np.zeros_like(G)
 for cls in [5,11]:
  v=valid&(s==cls);w=v.astype(np.float32);W=gaussian_filter(w,4.5)
  G0=gaussian_filter(G*w,4.5)/np.maximum(.001,W);Q0=gaussian_filter(Q*w,4.5)/np.maximum(.001,W)
  f=np.clip(G-G0,-.90,.65);h=np.clip(Q-Q0,-.90,.65)
  c=w*sm(.45,.93,W)*sm(.025,.070,g)*sm(.025,.070,n)*np.where(f*h>=0,1,.35)*np.exp(-np.abs(f-h)/.65)
  F[v]=f[v];H[v]=h[v];C[v]=c[v]
 return dict(F=F,H=H,C=C,S=s,W=valid)
a,b,h=[field(date) for date in dates]
stable=a['W']&b['W']&(a['S']==b['S'])
agreement=np.exp(-np.abs(a['F']-b['F'])/.30)*np.where(a['F']*b['F']>=0,1,.30)
conf=np.sqrt(a['C']*b['C'])*agreement*stable
value=(a['F']*a['C']+b['F']*b['C'])/np.maximum(a['C']+b['C'],.001)
C=gaussian_filter(conf,.35);F=np.clip(gaussian_filter(value*conf,.35)/np.maximum(C,.001),-.90,.65)
pred=F*C
clsW=gaussian_filter(stable.astype(np.float32),1.5)
clsP=gaussian_filter((stable&(a['S']==11)).astype(np.float32),1.5)/np.maximum(.001,clsW)
p512=np.array(Image.fromarray(pred.astype(np.float32)).resize((512,512),Image.Resampling.BILINEAR))
proxy=np.array(Image.fromarray(p512).resize((N,N),Image.Resampling.BILINEAR))
held=stable&h['W']&(h['S']==a['S'])&(h['C']>.18)
def metric(q):
 if q.sum()<10:return dict(count=int(q.sum()))
 obs=h['F'][q];return dict(count=int(q.sum()),zero_mae=float(abs(obs).mean()),proxy512_mae=float(abs(proxy[q]-obs).mean()),native_mae=float(abs(pred[q]-obs).mean()),native_corr=float(np.corrcoef(pred[q],obs)[0,1]))
rep=dict(scope='Separate dates, two clear training SCL class observations; source log green highpass per class, NIR and temporal corroboration; excludes class2 shadows; native-like 10m resample not true albedo or photo/render accuracy',dates_training=dates[:2],held=dates[2],source_grid=N,scale_m=2*L/N,stable_class_cells=int(stable.sum()),held_eligible=int(held.sum()),all=metric(held),strong=metric(held&(C>.35)),strong_detail=metric(held&(C>.35)&(abs(F)>.10)),snow=metric(held&(a['S']==11)),bare=metric(held&(a['S']==5)),visible=[])
for i in [1,2,3]:
 coord=[]
 for ax in 'xyz':
  q=np.asarray(Image.open(p/f'egl-cp051-candidate-world-{ax}-view-{i}.png')).astype(np.int32);coord.append(((q[:,:,0]<<16)|(q[:,:,1]<<8)|q[:,:,2])/16-200000)
 Q=np.stack(coord,axis=-1);valid=(Q[:,:,1]>-1500)&(abs(Q[:,:,0])<L)&(abs(Q[:,:,2])<L)
 X=np.clip(((Q[:,:,0]+L)/(2*L)*N).astype(int),0,N-1);Z=np.clip(((Q[:,:,2]+L)/(2*L)*N).astype(int),0,N-1)
 rep['visible'].append(dict(view=i,terrain_in_crop=int(valid.sum()),strong_train=int((valid&(C[Z,X]>.35)).sum()),strong_detail=int((valid&(C[Z,X]>.35)&(abs(F[Z,X])>.10)).sum()),held_strong=int((valid&held[Z,X]&(C[Z,X]>.35)).sum()),strong_class=int((valid&(clsW[Z,X]>.8)).sum())))
# Only train values enter the output atlas.
A=np.round(np.stack([(F+.90)/1.55,C,clsP,clsW],-1)*255).clip(0,255).astype(np.uint8)
out=d/'cp053-high-source-atlas.png';Image.fromarray(A).save(out)
rep['atlas_sha256']=hashlib.sha256(out.read_bytes()).hexdigest();rep['atlas_raw_sha256']=hashlib.sha256(A).hexdigest()
(d/'cp053-high-source-report.json').write_text(json.dumps(rep,indent=2))
# Evidence is satellite source contrast, not projected scenery.
proof=p/'proof';proof.mkdir(exist_ok=True)
img=Image.new('RGB',(N*3,N+35),(12,17,24));D=ImageDraw.Draw(img)
for k,(q,name) in enumerate([(proxy,'512px training proxy'),(pred,'Native corroborated contrast'),(h['F']*h['C'],'Entire held Nov 17 source')]):
 img.paste(Image.fromarray(np.uint8(np.clip(.5+q*.65,0,1)*255)).convert('RGB'),(k*N,35));D.text((k*N+10,8),name+' | modified Copernicus Sentinel data 2024',fill='white')
img.save(proof/'CP053-high-source-contrast.jpg',quality=89)
print(json.dumps(rep,indent=2))
