#!/usr/bin/env python3
"""Fictional source-grid camera screen only, not actual geographic access,
route, real climbing/safety advice or existing native renderer output."""
from pathlib import Path
import hashlib,json,time,resource
import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt,map_coordinates,label
from osgeo import gdal
p=Path('.');d=p/'data';gdal.UseExceptions();t0=time.monotonic()
acq=json.load(open(d/'cp054-pleiades-crop-acquisition.json'));src=d/'cp054-pleiades-2017-control-crop.tif';assert hashlib.file_digest(src.open('rb'),'sha256').hexdigest()==acq['crop_sha256']
H=gdal.Open(str(src)).ReadAsArray();qualified=np.array(Image.open(d/'cp054-qualified-native-mask.png').convert('L'))>127
full=qualified&(distance_transform_edt(np.pad(qualified,1))[1:-1,1:-1]*4>=65)
bare=np.array(Image.open(d/'cp068-persistent_bare-qualified-mask.png').convert('L'))>127
snow=np.array(Image.open(d/'cp068-persistent_snow-qualified-mask.png').convert('L'))>127
L,num=label(bare,np.ones((3,3),np.uint8));counts=np.bincount(L.ravel());counts[0]=0;k=int(np.argmax(counts));assert counts[k]==2902
core=L==k;inner=distance_transform_edt(np.pad(core,1))[1:-1,1:-1]
# Deterministic interior maximum of largest source-defined component, row-major
# tie resolution. Not a selected real site, path or physical access.
r,c=np.unravel_index(int(np.argmax(inner)),inner.shape)
# Source grid local metric east, north; virtual observer coordinates only.
C=np.array([c*4.,-r*4.]);W,Hpix=80,45
yy,xx=np.meshgrid((1-2*(np.arange(Hpix)+.5)/Hpix),(2*(np.arange(W)+.5)/W-1),indexing='ij');T=np.tan(np.deg2rad(25));A=16/9;PITCH=-.18
# March source-only heightfield at .5m step close, 2m to 250m, 4m to 1000m.
steps=np.r_[np.arange(.5,40.01,.5),np.arange(42,250.01,2),np.arange(254,1000.01,4)]
def sample(a,x,z,order=1,cval=0):
 return map_coordinates(a,[-z/4,x/4],order=order,mode='constant',cval=cval)
def eval_view(angle,dx=0):
 pos=C+np.array([dx,0.]);base=sample(H,pos[0:1],pos[1:2],cval=np.nan)[0];assert np.isfinite(base)
 eye=base+1.65
 # Terrain height-field ray positions in virtual source-grid metric space.
 az=np.deg2rad(angle);f=np.array([np.sin(az)*np.cos(PITCH),np.sin(PITCH),np.cos(az)*np.cos(PITCH)]);rt=np.array([np.cos(az),0.,-np.sin(az)]);up=np.cross(rt,f);up=-up # keep + vertical
 direction=f[None,:]+xx.reshape(-1,1)*rt[None,:]*A*T+yy.reshape(-1,1)*up[None,:]*T
 direction/=np.linalg.norm(direction,axis=1,keepdims=True)
 alive=np.ones(len(direction),bool);hit=np.full(len(direction),np.nan);hval=np.full(len(direction),np.nan);categories=np.zeros(len(direction),np.uint8)
 for ds in steps:
  ids=np.flatnonzero(alive)
  if not len(ids):break
  vx=pos[0]+direction[ids,0]*ds;vz=pos[1]+direction[ids,2]*ds
  hv=sample(H,vx,vz,cval=np.nan)
  valid=np.isfinite(hv)&(hv>4000)&(hv<9000)
  alive[ids[~valid]]=False
  hh=valid&(eye+direction[ids,1]*ds<=hv)
  if not hh.any():continue
  j=ids[hh];alive[j]=False;hit[j]=ds;hval[j]=hv[hh]
  good=sample(full.astype(np.float32),vx[hh],vz[hh])>.99999
  b=(sample(bare.astype(np.uint8),vx[hh],vz[hh],order=0)>0)&good
  s=(sample(snow.astype(np.uint8),vx[hh],vz[hh],order=0)>0)&good
  categories[j]=np.where(b,2,np.where(s,3,np.where(good,1,4)))
 n=len(direction);near=(hit>=5)&(hit<=150);mid=(hit>150)&(hit<=1000);good=(categories>=1)&(categories<=3);barepix=categories==2;snowpix=categories==3
 rel=float(np.percentile(hval[good],[95])[0]-np.percentile(hval[good],[5])[0]) if good.any() else 0.
 stats=dict(heading_index=int(angle//45),translation_model_m=dx,samples=n,valid_native_frame_fraction=float(good.mean()),bare_frame_fraction=float(barepix.mean()),near_bare_frame_fraction=float((barepix&near).mean()),near_native_frame_fraction=float((good&near).mean()),mid_native_frame_fraction=float((good&mid).mean()),snow_frame_fraction=float(snowpix.mean()),source_visible_height_relief_m=rel,unknown_or_sky_fraction=float((~np.isfinite(hit)).mean()),unsupported_hit_fraction=float((categories==4).mean()))
 # Score only source support and range coverage, not visual aesthetics.
 stats['coverage_quality_score']=float(min(stats['near_bare_frame_fraction']/.10,1)+min(stats['valid_native_frame_fraction']/.30,1)+min(stats['mid_native_frame_fraction']/.10,1))
 stats['qualified']=bool(stats['near_bare_frame_fraction']>=.10 and stats['valid_native_frame_fraction']>=.30 and stats['mid_native_frame_fraction']>=.05 and rel>=8)
 return stats
views=[eval_view(a) for a in range(0,360,45)]
best=sorted(views,key=lambda x:(not x['qualified'],-x['coverage_quality_score'],x['heading_index']))[0]
selected=[eval_view(best['heading_index']*45,x) for x in [0.,2.,-2.]]
res=dict(scope='Deterministic fictional source-grid virtual camera support, not actual native EGL, no real route/access/climb/conditions. 4m dated source, 2024 optical class separately. No new geometry.',source_component_cells=int(counts[k]),source_component_selection='largest 3-date bare component, max interior margin then row-major tie; no aesthetic selection',sample_frame=[80,45],virtual_eye_height_m=1.65,vertical_FOV_deg=50,frame_pitch_radians=-.18,ranges_m=[5,150,1000],heading_screen=views,selected_heading_index=best['heading_index'],fixed_translated=selected,gate='Each fixed and ±2m virtual source-grid translation must have ≥10% near bare, ≥30% full native, ≥5% mid native and ≥8m supported height relief.',candidate_gate_pass=all(x['qualified'] for x in selected),elapsed_s=time.monotonic()-t0,peak_rss_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
(d/'cp068-virtual-ray-support.json').write_text(json.dumps(res,indent=2));print(json.dumps(res,indent=2))
