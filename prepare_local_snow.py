#!/usr/bin/env python3
"""Source-time snow/other classification at native 20m scale for visual context.
Shadowed/invalid observations deliberately remain unknown. No subpixel geometry inferred.
"""
import json,base64,hashlib
from pathlib import Path
import numpy as np
from scipy.ndimage import gaussian_filter,map_coordinates
from osgeo import gdal
root=Path(__file__).parent;d=root/'data';gdal.UseExceptions()
meta=json.loads((d/'local-snow-acquisition.json').read_text())
def load(date,band):
 p=d/'satellite-cache'/f'local-{date}-{band}.tif';ds=gdal.Open(str(p));a=ds.ReadAsArray()
 if band!='scl':
  r=meta['dates'][date]['bands'][band]['assets'][0]['raster:bands'][0]
  assert r['scale']==.0001 and r['offset']==-.1
  a=a.astype(float)*r['scale']+r['offset']
 return a
def valid(scl):return np.isin(scl,[4,5,6,11])
def sm(a,b,x):q=np.clip((x-a)/(b-a),0,1);return q*q*(3-2*q)
def fields(dt):
 c=load(dt,'scl');green=load(dt,'green');swir=load(dt,'swir16');nir=load(dt,'nir')
 ok=valid(c);spectral=(green>.025)&(swir>.002)&(nir>.025)&ok
 ndsi=(green-swir)/np.maximum(green+swir,.001)
 s=(c==11).astype(float)
 snow_conf=sm(.2,.63,ndsi)*sm(.1,.25,nir)
 # spectral confidence supplements, not overrides class evidence
 p=np.where(spectral,.82*s+.18*snow_conf,s)
 return c,ok,spectral,p
c,good,sp,p=fields('2024-11-07');h,hgood,hsp,hp=fields('2024-11-17')
conf=gaussian_filter(good.astype(float),.65)
p=gaussian_filter(p*good,.65)/np.maximum(conf,.001)
# Local source coordinates to regional mesh atlas. CP003 baseline is prior source mask.
reg=json.loads((d/'satellite-appearance.json').read_text())['mask']
r=np.frombuffer(base64.b64decode(reg['b64']),np.uint8).reshape(reg['height'],reg['width'],3)/255
C,R=meta['dem_pixel_center'];win=meta['dem_window'];q=np.arange(256)+.5
xx=(C-win+q*2*win/256+.5)/2-.5;zz=(R-win+q*2*win/256+.5)/2-.5
z,x=np.meshgrid(zz,xx,indexing='ij');prior=map_coordinates(r[:,:,0],[z,x],order=1,mode='nearest')
priorConf=map_coordinates(r[:,:,1],[z,x],order=1,mode='nearest')
fused=p*conf*.9+prior*(1-conf*.9)
def score(mask,a):return {'count':int(mask.sum()),'agreement':float(np.mean((a[mask]>.5)==(h[mask]==11)))}
evaluate=hgood&(priorConf>.3)
out=np.round(np.stack([p,conf,sp.astype(float)],axis=-1)*255).astype(np.uint8);raw=out.tobytes()
asset={'width':256,'height':256,'sha256':hashlib.sha256(raw).hexdigest(),'b64':base64.b64encode(raw).decode(),'world_center_dem_px':meta['dem_pixel_center'],'world_window_dem_px':win}
(d/'local-snow.json').write_text(json.dumps(asset,separators=(',',':'))+'\n')
rep={'training_class_valid':int(good.sum()),'holdout_class_valid':int(hgood.sum()),'spectral_train_valid':int(sp.sum()),'spectral_holdout_valid':int(hsp.sum()),'center_4x4_known_train':int(good[126:130,126:130].sum()),'center_4x4_known_holdout':int(hgood[126:130,126:130].sum()),'prior_on_known_holdout':score(evaluate,prior),'fine_local_on_known_holdout':score(evaluate,fused),'nearfield_evidence_limit':'The central 4x4 footprint is shadowed, class unknown. No precise snow, debris or ice positions can be inferred at that scenic patch. Fine regional mask is only used when source class is valid; close-up shapes/material details are modeled, not measured.'}
(d/'local-snow-report.json').write_text(json.dumps(rep,indent=2)+'\n');print(json.dumps(rep,indent=2))
