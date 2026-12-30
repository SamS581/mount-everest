#!/usr/bin/env python3
"""Fixed train-only conditional incidence diagnostic. Never installs normals."""
import json,base64,hashlib,sys
from pathlib import Path
import numpy as np
from scipy.ndimage import map_coordinates,binary_erosion
from PIL import Image,ImageDraw
from osgeo import gdal
r=Path(__file__).parent;d=r/'data';gdal.UseExceptions()
m=json.loads((d/'cp017-native-acquisition.json').read_text());rec=json.loads((d/'cp027-bounded-acquisition.json').read_text());N=m['size']
dates=['2024-10-28','2024-11-07','2024-11-17'] if '--season' not in sys.argv else ['2024-11-07','2024-02-11','2024-02-16','2024-04-26','2024-11-17'];mode='autumn' if '--season' not in sys.argv else 'seasonal';k=len(dates)-1
def solar(date):
 p=[z['properties'] for z in rec['dates'][date]['items']];az,el=np.radians([np.median([z['view:sun_azimuth'] for z in p]),np.median([z['view:sun_elevation'] for z in p])])
 return [np.sin(az)*np.cos(el),np.sin(el),-np.cos(az)*np.cos(el)]
S=np.array([solar(date) for date in dates])
def read(date,b):
 q=rec['dates'][date]['bands'][b];p=r/q['path'];assert hashlib.sha256(p.read_bytes()).hexdigest()==q['sha256'];a=gdal.Open(str(p)).ReadAsArray();assert a.shape==(N,N)
 return a if b=='scl' else a.astype(float)*.0001-.1
Q=np.stack([read(date,'scl') for date in dates],-1)
# Terrain proxy reconstructed exactly from packed source with coarse
# bilinear interpolation along outer part (not full fine native source).
def decode_lod(name,n):
 q=json.loads((d/('lod-'+name+'.json')).read_text());raw=base64.b64decode(q['b64']);assert hashlib.sha256(raw).hexdigest()==q['sha256'];a=np.frombuffer(raw,np.uint8).reshape(n,n,5)
 return np.ascontiguousarray(a[:,:,:2]).view('<i2').reshape(n,n).astype(float)
yy,xx=np.mgrid[:1024,:1024];A=map_coordinates(decode_lod('coarse',256),[yy/4,xx/4],order=1,mode='nearest')
A[256:769,256:769]=decode_lod('inner',513)
for name in ['mountain-dem','nuptse-dem','glacier-dem']:
 q=json.loads((d/(name+'.json')).read_text());a=np.frombuffer(base64.b64decode(q['b64']),np.uint8).reshape(q['height'],q['width'],5);h=np.ascontiguousarray(a[:,:,:2]).view('<u2').reshape(q['height'],q['width'])*q['height_scale']+q['height_offset'];A[q['R0']:q['R1']+1,q['C0']:q['C1']+1]=h[::q['sub'],::q['sub']]
step=json.loads((d/'lod-report.json').read_text())['step_m'];gy,gx=np.gradient(A,step);L=np.sqrt(1+gx*gx+gy*gy);C,R=m['dem_pixel_center'];W=m['dem_window'];cc,rr=np.meshgrid(C-W+(np.arange(N)+.5)*2*W/N,R-W+(np.arange(N)+.5)*2*W/N)
normal=np.stack([map_coordinates(a,[rr,cc],order=1,mode='nearest') for a in [-gx/L,1/L,-gy/L]],-1);normal/=np.maximum(np.linalg.norm(normal,axis=-1,keepdims=True),1e-6)
cos=normal@S.T
rep={'training_dates':dates[:-1],'heldout_date':dates[-1],'S':S.tolist(),'training_rank':int(np.linalg.matrix_rank(S[:k])),'training_condition_on_nonzero_singular':float(np.linalg.cond(S[:k])),'all_condition':float(np.linalg.cond(S)),'training_singular_values':np.linalg.svd(S[:k],compute_uv=False).tolist(),'all_singular_values':np.linalg.svd(S,compute_uv=False).tolist()}
bare=np.all(Q==5,axis=2)&np.all(cos>.25,axis=2);interior=binary_erosion(bare,iterations=1)
rep.update({'all_date_bare_and_positive_incidence':int(bare.sum()),'all_date_bare_interior_one_cell':int(interior.sum()),'mask_gate':'Seasonal >=10000 bare and >=5000 eroded interior pixels, condition <=30; masks alone not reflectance or stability proof.'})
if '--mask-only' in sys.argv:
 (d/'cp027-seasonal-mask-report.json').write_text(json.dumps(rep,indent=2)+'\n');print(json.dumps(rep,indent=2));exit()
G=np.stack([read(date,'green') for date in dates],-1);M=np.stack([read(date,'nir') for date in dates],-1)
valid=(Q==5)&(G>.055)&(M>.045)&(G<.8)&(M<.9)&(cos>.25)
ratio=np.log(np.maximum(G,.01)/np.maximum(M,.01));train=np.all(valid[:,:,:k],axis=-1)&(np.ptp(ratio[:,:,:k],axis=-1)<.15);test=train&valid[:,:,k]&(abs(ratio[:,:,k]-np.mean(ratio[:,:,:k],axis=-1))<.15)
C0=cos[:,:,:k]
def fit(B):
 rho=np.sum(C0*B[:,:,:k],axis=-1)/np.maximum(np.sum(C0*C0,axis=-1),.01);g0=normal*rho[:,:,None];pred0=np.clip(g0@S[k],0,1)
 # Fixed regularized diagnostic only; no unconstrained 3D truth.
 lam=.01;S2=S[:k];J=np.linalg.inv(S2.T@S2+lam*np.eye(3))@S2.T;g=g0+(B[:,:,:k]-g0@S2.T)@J.T;pred=np.clip(g@S[k],0,1)
 gn=g/np.maximum(np.linalg.norm(g,axis=-1,keepdims=True),1e-6);angle=np.degrees(np.arccos(np.clip(np.sum(gn*normal,axis=-1),-1,1)))
 return {'holdout_n':int(test.sum()),'baseline_MAE':float(abs(pred0-B[:,:,k])[test].mean()),'prior_constrained_MAE':float(abs(pred-B[:,:,k])[test].mean()),'median_normal_change_deg':float(np.median(angle[train])),'p95_normal_change_deg':float(np.quantile(angle[train],.95))},pred0,pred
ge,g0,g1=fit(G);ni,n0,n1=fit(M);rep.update(training_bright_bare=int(train.sum()),held_bright_bare=int(test.sum()),green=ge,nir=ni,qualification='Ideal conditional Lambertian proxy, not true source albedo, measured geometry/current conditions; held data not used in fitting.')
(d/f'cp027-{mode}-illumination-report.json').write_text(json.dumps(rep,indent=2)+'\n');print(json.dumps(rep,indent=2))
canvas=Image.new('RGB',(1200,432),'white');di=ImageDraw.Draw(canvas)
for i,(im,lab) in enumerate([(g0,'DEM normal, fitted intensity'),(g1,'Prior-constrained candidate'),(G[:,:,k],'Whole held date actual green')]):
 v=np.zeros((N,N),np.uint8);v[test]=np.clip(im[test]*500,0,255).astype(np.uint8);canvas.paste(Image.fromarray(v).resize((400,400)),(400*i,32));di.text((400*i+5,5),lab,fill='black');di.text((400*i+5,18),'Modified Copernicus Sentinel data 2024',fill='black')
canvas.save(r/'proof'/f'CP027-{mode}-incidence-diagnostic.jpg',quality=91)
