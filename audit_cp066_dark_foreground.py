#!/usr/bin/env python3
"""Prior actual raw source-support audit, not current conditions/actual access.
No model changes. Frozen near250m and dark luminance<=30 vs noon>=100."""
from pathlib import Path
import numpy as np,json,hashlib,resource,time
from PIL import Image
from scipy.ndimage import distance_transform_edt,map_coordinates
from osgeo import gdal
from pyproj import Transformer
p=Path('.');d=p/'data';gdal.UseExceptions();start=time.monotonic()
s=json.load(open(d/'cp040-summit-source-audit.json'));lod=json.load(open(d/'lod-report.json'));bounds=json.load(open(d/'satellite-acquisition.json'))['grid']['bounds'];o=lod['origin_px'];step=lod['step_m'];merc=(bounds[2]-bounds[0])/1024
def sha(f):return hashlib.file_digest(f.open('rb'),'sha256').hexdigest()
for n in ['dem','aux']:assert sha(d/f'cp040-summit-native-{n}.tif')==s['source_crop_checksums'][n]
dem=gdal.Open(str(d/'cp040-summit-native-dem.tif'));h=dem.ReadAsArray().astype(float);gt=dem.GetGeoTransform();a=gdal.Open(str(d/'cp040-summit-native-aux.tif')).ReadAsArray()
ok=(a[0]==1)&(a[1]>0)&(a[1]<=100)&np.isfinite(h)&(h>4000)&(h<9000)
dist=distance_transform_edt(np.pad(ok,1))[1:-1,1:-1]*8
tf=Transformer.from_crs(3857,32645,always_xy=True);views=json.load(open(d/'cp040-peak-native-views.json'))['highest_views'];vids=[0,2,4,6,8,9]
rows=[]
for i,vid in enumerate(vids,1):
 pose=views[vid];W=[];raw=[]
 for n in 'xyz':
  b=np.array(Image.open(p/f'egl-cp051-peak-world-{n}-view-{i}.png').convert('RGB'),np.int32);q=b[:,:,0]*65536+b[:,:,1]*256+b[:,:,2];raw.append(q>0);W.append((q/16-200000).astype(np.float32))
 valid=raw[0]&raw[1]&raw[2];x,y,z=W
 near=valid&(np.hypot(x-pose['x'],z-pose['z'])<=250)
 E,N=tf.transform(bounds[0]+(x.astype(float)/step+o+.5)*merc,bounds[3]-(z.astype(float)/step+o+.5)*merc);u=(E-gt[0])/8-.5;v=(N-gt[3])/-8-.5
 def sample(ar,order=1):return map_coordinates(ar,[v,u],order=order,mode='constant',cval=0)
 sup=sample(ok.astype(np.float32));dd=sample(dist);hh=sample(h)+s['scene_fixed_offset_m']-5000
 cls=sample(a[0],0);full=(sup>.99999)&(dd>=48);partial=(sup>.99999)&(dd<48);mixed=~(full|partial)&(cls==1);fill=(cls==2);unknown=~(full|partial|mixed|fill)
 # A dark foreground pixel requires exact prior color pair and archived ray.
 aa=np.array(Image.open(p/f'egl-cp065-baseline-view-{i}.png').convert('RGB'),np.float32);bb=np.array(Image.open(p/f'egl-cp065-candidate-view-{i}.png').convert('RGB'),np.float32)
 luma=np.array([.2126,.7152,.0722],np.float32);A=aa@luma;B=bb@luma;dark=near&(B<=30)&(A>=100)
 # Explicit masks based on measured native source provenance only.
 def stats(mask):
  n=int(mask.sum());q=mask&full
  return dict(pixels=n,frame_fraction=float(mask.mean()),full_margin_pixels=int(q.sum()),transition_pixels=int((mask&partial).sum()),mixed_boundary_pixels=int((mask&mixed).sum()),class2_fill_pixels=int((mask&fill).sum()),unknown_pixels=int((mask&unknown).sum()),full_margin_MAE_m=float(np.abs(y[q]-hh[q]).mean()) if q.any() else None,full_margin_error_gt4m=int((q&(np.abs(y-hh)>4)).sum()),median_relative_distance_m=float(np.median(np.hypot(x[mask]-pose['x'],z[mask]-pose['z']))) if n else None)
 rows.append(dict(view=i,near=stats(near),dark_near=stats(dark)))
 print(rows[-1],flush=True)
# No near source correction unless at least 1% whole frame is both pronounced
# dark-near and full native support with >4m deviation in ≥2 distinct cardinal
# and ≥1 translated, AND independent source registration is qualified.
gate=sum(r['dark_near']['full_margin_error_gt4m']>=3600 for r in rows[:4])>=2 and any(r['dark_near']['full_margin_error_gt4m']>=3600 for r in rows[4:])
out=dict(scope='Existing CP051 actual coordinate maps and CP065 raw native comparison; source class/support audit, not survey or current conditions. No source material or geometry altered.',near_radius_m=250,dark_candidate_luma_max=30,prior_luma_min=100,full_native_margin_m=48,source_hashes=s['source_crop_checksums'],views=rows,same_fitting_source_gate=bool(gate),independent_finer_high_model_registration='CP056 failed; no acceptable independent 4m transfer',elapsed_s=time.monotonic()-start,peak_rss_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
(d/'cp066-dark-foreground-source-support.json').write_text(json.dumps(out,indent=2))
