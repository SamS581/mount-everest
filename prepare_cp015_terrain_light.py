#!/usr/bin/env python3
"""Geographic terrain horizon cache, no additional survey or photo projection.
Compute visible sun and projected horizontal sky fraction on the committed
DEM surface. The fraction is a bounded diffuse-light approximation, not HDRI."""
import json,base64,hashlib
from pathlib import Path
import numpy as np
from scipy.ndimage import map_coordinates
root=Path(__file__).parent; d=root/'data'
def j(s):return json.loads((d/(s+'.json')).read_text())
def dec(q,h,w,unsigned=False):
 raw=base64.b64decode(q['b64']);a=np.frombuffer(raw,np.uint8).reshape(h,w,5)
 return np.ascontiguousarray(a[:,:,:2]).view('<u2' if unsigned else '<i2').reshape(h,w)
lod=j('lod-report');s=lod['step_m'];coarse=dec(j('lod-coarse'),256,256);inner=dec(j('lod-inner'),513,513)
west=j('west-vista-terrain');wh=dec(west,west['height'],west['width'])
patches=[]
for name in ('mountain-dem','nuptse-dem','glacier-dem'):
 q=j(name);h=dec(q,q['height'],q['width'],True)*q['height_scale']+q['height_offset'];patches.append((q,h))
# Interpolate packed underlying DEM, respecting native/coarse geographic patches.
# This lighting proxy need not claim exact fine authored micro-relief shadows.
def sample(r,c):
 a=map_coordinates(coarse.astype(np.float32),[r/4,c/4],order=1,mode='nearest');v=(r>=256)&(r<=768)&(c>=256)&(c<=768)
 a=np.where(v,map_coordinates(inner.astype(np.float32),[r-256,c-256],order=1,mode='nearest'),a)
 v=(r>=west['R0'])&(r<=west['R1'])&(c>=west['C0'])&(c<=west['C1'])
 a=np.where(v,map_coordinates(wh.astype(np.float32),[r-west['R0'],c-west['C0']],order=1,mode='nearest'),a)
 for q,h in patches:
  v=(r>=q['R0'])&(r<=q['R1'])&(c>=q['C0'])&(c<=q['C1'])
  y=map_coordinates(h.astype(np.float32),[(r-q['R0'])*q['sub'],(c-q['C0'])*q['sub']],order=1,mode='nearest')
  a=np.where(v,y,a)
 return a
# Evaluate a single interpolated high-resolution landscape grid. Half-native
# grid samples are interpolation, not new terrain measurements.
G=2041;R,C=np.meshgrid(np.arange(G,dtype=np.float32)*.5,np.arange(G,dtype=np.float32)*.5,indexing='ij')
A=sample(R,C)
del C,R
N=512; westmat=j('west-vista-material');cx,cy=westmat['center_dem_pixels'];win=westmat['window_dem_pixels']
axis=(np.arange(N,dtype=np.float32)+.5)*2*win/N
C,R=np.meshgrid(cx-win+axis,cy-win+axis);Z=sample(R,C)
# Log-distance steps include 1/2 native-cell increments nearby.
dist=np.unique(np.r_[np.arange(s*.5,s*4,s*.5),np.geomspace(s*4,16000,75)]).astype(np.float32)
def horizon(r,c,z,az,distances):
 out=np.full_like(z,-1.)
 for t in distances:
  rr=r+np.sin(az)*t/s;cc=c+np.cos(az)*t/s
  v=(rr>=0)&(rr<=1020)&(cc>=0)&(cc<=1020)
  y=map_coordinates(A,[rr*2,cc*2],order=1,mode='nearest')
  out=np.maximum(out,np.where(v,(y-z-1.5)/t,-1))
 return out
def sunvis(r,c,z,sun,distances):
 az=np.arctan2(sun[2],sun[0]);a=horizon(r,c,z,az,distances)
 tan=sun[1]/np.hypot(sun[0],sun[2]);return np.clip((tan-a+.012)/.024,0,1)
S=[]
for sun in [westmat['sun_east_up_south'],lod['sun_east_up_south']]:
 S.append(sunvis(R,C,Z,sun,dist))
sky=np.zeros_like(Z)
for az in np.arange(12)*np.pi/6:
 h=np.maximum(horizon(R,C,Z,az,dist),0)
 sky+=1/(1+h*h)/12
# Independent denser in-between samples and more directions, no fitted parameters.
rng=np.random.default_rng(15015);r=rng.uniform(cy-win+2,cy+win-2,1024).astype(np.float32);c=rng.uniform(cx-win+2,cx+win-2,1024).astype(np.float32);z=sample(r,c)
dense=np.unique(np.r_[np.arange(s*.25,s*4,s*.25),np.geomspace(s*4,16000,200)]).astype(np.float32)
refsky=np.zeros_like(z)
for az in np.arange(48)*np.pi/24:
 h=np.maximum(horizon(r,c,z,az,dense),0);refsky+=1/(1+h*h)/48
u=(c-(cx-win))*N/(2*win)-.5;v=(r-(cy-win))*N/(2*win)-.5
q=map_coordinates(sky,[v,u],order=1,mode='nearest')
res={'count':len(r),'sky_MAE_to_denser_same_DEM':float(abs(q-refsky).mean()),'sky_prior_open_MAE':float(abs(1-refsky).mean()),'sky_dense_minmax':[float(refsky.min()),float(refsky.max())],'sun':[]}
for mat,sun in zip(S,[westmat['sun_east_up_south'],lod['sun_east_up_south']]):
 truth=sunvis(r,c,z,sun,dense);pred=map_coordinates(mat,[v,u],order=1,mode='nearest')
 res['sun'].append({'MAE':float(abs(pred-truth).mean()),'binary_agreement':float(((pred>.5)==(truth>.5)).mean())})
raw=np.round(np.clip(np.stack([S[0],S[1],sky],-1),0,1)*255).astype(np.uint8).tobytes()
p={'width':N,'height':N,'sha256':hashlib.sha256(raw).hexdigest(),'b64':base64.b64encode(raw).decode(),'center_dem_pixels':[cx,cy],'window_dem_pixels':win,'channels':'western illustrative afternoon direct visibility; generic day direct visibility; projected horizontal sky fraction'}
(d/'west-terrain-light.json').write_text(json.dumps(p,separators=(',',':'))+'\n')
res.update({'grid_spacing_m':2*win*s/N,'underlying_DEM_native_m':s,'max_trace_distance_m':16000,'azimuth_samples':12,'independent_azimuth_samples':48,'direct_full_shadow_counts':[int((x<.01).sum()) for x in S],'sky_range':[float(sky.min()),float(sky.max())],'limits':'Derived geographic lighting approximation; same underlying source terrain, not measured irradiance, actual weather, independent survey or navigation aid. Skips authored nearfield relief; preserves prior nearfield direct/contact.'})
(d/'west-terrain-light-report.json').write_text(json.dumps(res,indent=2)+'\n');print(json.dumps(res,indent=2))
