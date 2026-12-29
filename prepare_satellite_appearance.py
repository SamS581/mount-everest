#!/usr/bin/env python3
"""Create bounded, source-guided material distribution. Nov17 is evaluation only."""
import math,json,base64,hashlib
from pathlib import Path
import numpy as np
from scipy.ndimage import gaussian_filter,zoom
from osgeo import gdal
root=Path(__file__).parent;d=root/'data';cache=d/'satellite-cache'
a=json.loads((d/'satellite-acquisition.json').read_text())
def read(date,band):return gdal.Open(str(cache/f'{date}-{band}.tif')).ReadAsArray()
train=read('2024-11-07','scl')
hold=read('2024-11-17','scl')
def known(x):return np.isin(x,[4,5,6,11])
vt=known(train);vh=known(hold);snow=train==11;sh=hold==11
weight=gaussian_filter(vt.astype(float),.75)
prob=gaussian_filter((vt&snow).astype(float),.75)/np.maximum(weight,.001)
# Source-normalized broad tint, not BRDF or recovered physical albedo.
rgb=[]
for key in ('red','green','blue'):
 rs=a['dates']['2024-11-07']['items'][0]['assets'][key]['raster:bands'][0]
 assert rs['scale']==.0001 and rs['offset']==-.1,rs
 rgb.append(np.clip(read('2024-11-07',key)*rs['scale']+rs['offset'],.001,1))
rgb=np.stack(rgb,axis=-1)
def decode(name,shape):
 b=json.loads((d/f'lod-{name}.json').read_text());x=np.frombuffer(base64.b64decode(b['b64']),np.uint8).reshape(*shape,5)
 h=np.ascontiguousarray(x[:,:,:2]).view('<i2').reshape(shape).astype(float)
 normals=np.ascontiguousarray(x[:,:,2:4]).view(np.int8).astype(float)/127
 return h,normals
h,n=decode('coarse',(256,256));hc,nc=decode('inner',(513,513))
# coarse grid has sample centers 0,4,...,1020, so interpolate to source crop centers 0.5,2.5,...
from scipy.ndimage import map_coordinates
q=(np.arange(512)*2+.5)/4
z,x=np.meshgrid(q,q,indexing='ij')
hi=map_coordinates(h,[z,x],order=1,mode='nearest')
nn=np.stack([map_coordinates(n[:,:,i],[z,x],order=1,mode='nearest') for i in range(2)],axis=-1)
s=(np.arange(512)*2+.5)-256
m=(s>=0)&(s<=512);zz,xx=np.meshgrid(s[m],s[m],indexing='ij')
hi[np.ix_(m,m)]=map_coordinates(hc,[zz,xx],order=1)
for k in range(2):nn[:,:,k][np.ix_(m,m)]=map_coordinates(nc[:,:,k],[zz,xx],order=1)
ny=np.sqrt(np.maximum(0,1-np.sum(nn*nn,axis=-1)))
p=a['dates']['2024-11-07']['items'];az=np.median([f['properties']['view:sun_azimuth'] for f in p]);el=np.median([f['properties']['view:sun_elevation'] for f in p])
azr,elr=np.radians([az,el]);sun=np.array([math.sin(azr)*math.cos(elr),math.sin(elr),-math.cos(azr)*math.cos(elr)])
inc=np.maximum(0,nn[:,:,0]*sun[0]+ny*sun[1]+nn[:,:,1]*sun[2])
# Limit source color fitting to sufficiently sunlit and known class pixels.
lit=inc>.35;norm=rgb/np.maximum(.35,inc[:,:,None])
tint=np.ones_like(norm)
for cls in (False,True):
 valid=vt&lit&(snow==cls)
 median=np.median(norm[valid],axis=0)
 raw=np.clip(norm/median,.55,1.45)
 ww=gaussian_filter(valid.astype(float),2)
 local=np.stack([gaussian_filter(raw[:,:,i]*valid,2)/np.maximum(ww,.001) for i in range(3)],axis=-1)
 selection=(prob>.5)==cls
 tint[selection]=1+(local[selection]-1)*np.clip(ww[selection,None]*2,0,1)
def smooth(a,b,x):
 q=np.clip((x-a)/(b-a),0,1);return q*q*(3-2*q)
base=smooth(.23,.83,smooth(.58,.92,ny))*smooth(5150,5800,hi)
fused=base*(1-weight*.94)+prob*weight*.94
def score(v,p):
 return dict(n=int(v.sum()),agreement=float(np.mean((p[v]>.5)==sh[v])),snow_iou=float(np.sum(v&(p>.5)&sh)/np.sum(v&((p>.5)|sh))))
def pack(arr):
 b=arr.astype(np.uint8).tobytes();return {'width':arr.shape[1],'height':arr.shape[0],'sha256':hashlib.sha256(b).hexdigest(),'b64':base64.b64encode(b).decode()}
mask=pack(np.round(np.stack([prob,weight,np.zeros_like(prob)],axis=-1)*255))
tint=pack(np.round((np.clip(tint,.55,1.45)[::2,::2]-.55)/.9*255))
out={'mask':mask,'tint':tint,'sun_east_up_south':sun.tolist(),'solar_azimuth_deg':float(az),'solar_elevation_deg':float(el)}
(d/'satellite-appearance.json').write_text(json.dumps(out,separators=(',',':'))+'\n')
rep={'training_known':int(vt.sum()),'heldout_known':int(vh.sum()),'joint_known':int((vt&vh).sum()),'heldout_base_analytic_no_noise':score(vh,base),'heldout_source_guided':score(vh,fused),'training_holdout_class_agreement':float(np.mean(snow[vt&vh]==sh[vt&vh])),'solar':{k:v for k,v in out.items() if k not in ('mask','tint')},'limitations':'SCL labels are satellite classifier outputs and seasonal snow may differ; this is not survey accuracy or independent rendered-image accuracy. Analytic baseline omits spatial procedural noise in browser.'}
(d/'satellite-appearance-report.json').write_text(json.dumps(rep,indent=2)+'\n');print(json.dumps(rep,indent=2))
