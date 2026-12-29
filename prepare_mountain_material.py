#!/usr/bin/env python3
"""Source-constrained visual mountain color; no BRDF or measured ice geometry claim."""
import json,base64,hashlib,math
from pathlib import Path
import numpy as np
from scipy.ndimage import gaussian_filter,map_coordinates
from osgeo import gdal
root=Path(__file__).parent;d=root/'data';gdal.UseExceptions()
meta=json.loads((d/'mountain-spectral-acquisition.json').read_text())
m=json.loads((d/'mountain-dem.json').read_text());lod=json.loads((d/'lod-inner.json').read_text())
buf=np.frombuffer(base64.b64decode(m['b64']),np.uint8).reshape(m['height'],m['width'],5)
norm=np.ascontiguousarray(buf[:,:,2:4]).view(np.int8).astype(float)/127
old=np.frombuffer(base64.b64decode(lod['b64']),np.uint8).reshape(513,513,5)
oldnorm=np.ascontiguousarray(old[:,:,2:4]).view(np.int8).astype(float)/127
C,R=meta['dem_pixel_center'];win=meta['dem_window'];N=meta['size']
q=np.arange(N)+.5;cc,rr=np.meshgrid(C-win+q*2*win/N,R-win+q*2*win/N)
# The same physical normals used in the bounded alternate DSM; unchanged
# central Mapzen normals outside the alternate region.
mt=(cc>=m['C0'])&(cc<=m['C1'])&(rr>=m['R0'])&(rr<=m['R1'])
n=np.stack([map_coordinates(oldnorm[:,:,i],[rr-256,cc-256],order=1,mode='nearest') for i in range(2)],axis=-1)
for i in range(2):
 n[:,:,i][mt]=map_coordinates(norm[:,:,i],[(rr[mt]-m['R0'])*m['sub'],(cc[mt]-m['C0'])*m['sub']],order=1,mode='nearest')
ny=np.sqrt(np.maximum(0,1-np.sum(n*n,axis=-1)))
stac=json.loads((d/'satellite-acquisition.json').read_text())
def sample(date,band):
 p=d/'satellite-cache'/f'mountain-{date}-{band}.tif';a=gdal.Open(str(p)).ReadAsArray()
 if band=='scl':return a
 a=a.astype(float);rb=meta['dates'][date]['bands'][band]['assets'][0]['raster:bands'][0];assert rb['scale']==.0001 and rb['offset']==-.1
 return a*rb['scale']+rb['offset']
def fields(date):
 s=sample(date,'scl');rgb=np.stack([sample(date,b) for b in ('red','green','blue')],axis=-1)
 ps=stac['dates'][date]['items'];az,el=np.radians([np.median([f['properties']['view:sun_azimuth'] for f in ps]),np.median([f['properties']['view:sun_elevation'] for f in ps])])
 sun=np.array([math.sin(az)*math.cos(el),math.sin(el),-math.cos(az)*math.cos(el)])
 cos=np.maximum(0,n[:,:,0]*sun[0]+ny*sun[1]+n[:,:,1]*sun[2])
 valid=np.isin(s,[4,5,6,11])&np.all(rgb>.018,axis=-1)&np.all(rgb<1.4,axis=-1)&(cos>.28)
 # Bounded first-order topographic normalization, not retrieval of actual
 # material albedo or BRDF, excludes shadows/cloud and poor incidence.
 normalized=rgb/(.3+.7*cos[:,:,None])
 return s,normalized,valid,sun
s,rgb,v,sun=fields('2024-11-07');h,hRGB,hv,hsun=fields('2024-11-17')
prior=json.loads((d/'satellite-appearance.json').read_text())
def unpack(key):
 a=prior[key];return np.frombuffer(base64.b64decode(a['b64']),np.uint8).reshape(a['height'],a['width'],3)/255.
mask0=unpack('mask')
tint0=unpack('tint')
coarseMask=np.stack([map_coordinates(mask0[:,:,i],[(rr+.5)/2-.5,(cc+.5)/2-.5],order=1,mode='nearest') for i in range(2)],axis=-1)
coarseTint=np.stack([map_coordinates(tint0[:,:,i],[(rr+.5)/4-.5,(cc+.5)/4-.5],order=1,mode='nearest') for i in range(3)],axis=-1)*.9+.55
result=np.ones_like(rgb)
expected=np.ones_like(rgb)
holdExpect=np.ones_like(rgb)
confidence=np.zeros_like(v,dtype=float)
# Fine source-guided class tint recovers real spatial structure only where
# known positive reflectance and local incidence support it.
snow=s==11
for cls in (False,True):
 selected=v&(snow==cls)
 assert selected.sum()>100
 med=np.median(rgb[selected],axis=0)
 expected[snow==cls]=med
 holdExpect[(h==11)==cls]=med
 raw=np.clip(rgb/med,.42,1.58)
 W=gaussian_filter(selected.astype(float),.65)
 part=np.stack([gaussian_filter(raw[:,:,i]*selected,.65)/np.maximum(W,.001) for i in range(3)],axis=-1)
 use=snow==cls
 result[use]=part[use]
 confidence[use]=W[use]
conf=np.clip(confidence,0,1)
# Source terrain material confidence texture; unknown areas fall back toward
# prior source and physically modeled small-scale strata.
known=np.isin(s,[4,5,6,11]);Cmask=gaussian_filter(known.astype(float),.6);snowprob=gaussian_filter((known&snow).astype(float),.6)/np.maximum(Cmask,.001)
# No use of holdout to fit color or masks.
target=hRGB/holdExpect
mask=hv&v&(s==h)&(coarseMask[:,:,1]>.5)&(conf>.7)
def err(x):
 return {'n':int(mask.sum()),'mean_abs_ratio_error':float(np.abs(x[mask]-target[mask]).mean()),'median_abs_ratio_error':float(np.median(np.abs(x[mask]-target[mask])))}
fused=result*(conf[:,:,None]*.85)+coarseTint*(1-conf[:,:,None]*.85)
def pack(a):
 raw=np.ascontiguousarray(np.round(a).astype(np.uint8)).tobytes();return dict(width=a.shape[1],height=a.shape[0],sha256=hashlib.sha256(raw).hexdigest(),b64=base64.b64encode(raw).decode())
out={'mask':pack(np.stack([snowprob,Cmask,conf],axis=-1)*255),'tint':pack((np.clip(result,.42,1.58)-.42)/1.16*255),'center_dem_pixels':[C,R],'window_dem_pixels':win,'limits':'Source-derived relative tint only in sufficiently illuminated, positively measured and known class areas; no nearfield physical albedo, BRDF, or glacier geometry claim.'}
(d/'mountain-material.json').write_text(json.dumps(out,separators=(',',':'))+'\n')
report={'training_valid':int(v.sum()),'independent_valid':int(hv.sum()),'holdout_comparison_prior_tint':err(coarseTint),'holdout_comparison_fine_tint':err(fused),'training_sun':sun.tolist(),'holdout_sun':hsun.tolist(),'limits':'Same-class, positively measured independent-date reflectance ratio compared with training-date class median; normalized by bounded DEM incidence correction, not calibrated BRDF or image-space rendering ground truth. Excluded shadows, invalid and changed classes.'}
(d/'mountain-material-report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
