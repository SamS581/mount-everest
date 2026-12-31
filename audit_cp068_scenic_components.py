#!/usr/bin/env python3
"""Source-only screen for a distinct fictional scenic terrain. No current
conditions, actual terrain access/route, safe placement or summit claims."""
from pathlib import Path
import hashlib,json,resource,time
import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt,map_coordinates,label
from osgeo import gdal
p=Path('.');d=p/'data';gdal.UseExceptions();start=time.monotonic()
def sha(f):return hashlib.file_digest(f.open('rb'),'sha256').hexdigest()
acq=json.load(open(d/'cp054-pleiades-crop-acquisition.json'));reg=json.load(open(d/'cp054-source-alignment-report.json'));assert reg['held_stable_aligned']['MAE_m']<2
path=d/'cp054-pleiades-2017-control-crop.tif';assert sha(path)==acq['crop_sha256'];ds=gdal.Open(str(path));H=ds.ReadAsArray();gt=ds.GetGeoTransform();qy=np.array(Image.open(d/'cp054-qualified-native-mask.png').convert('L'))>127;assert qy.shape==H.shape and qy.sum()==230392
dist=distance_transform_edt(np.pad(qy,1))[1:-1,1:-1]*4;full=qy&(dist>=65)
x0,y0=reg['fitted_horizontal_source_sampling_shift_m']
r,c=np.indices(H.shape,dtype=np.float32);e=gt[0]+(c+.5)*4-x0;n=gt[3]-(r+.5)*4-y0
decl=json.load(open(d/'cp054-stable-proxy-acquisition.json'));a=[]
for date in ['2024-10-28','2024-11-07','2024-11-17']:
 f=d/f'cp054-scl/{date}-scl.tif';assert sha(f)==decl['dates'][date]['sha256'];s=gdal.Open(str(f));a.append((s.ReadAsArray(),s.GetGeoTransform()))
assert all(x[1]==a[0][1] for x in a)
sg=a[0][1];u=(e-sg[0])/sg[1]-.5;v=(n-sg[3])/sg[5]-.5
classes={}
for name,cls in [('persistent_bare',5),('persistent_snow',11)]:
 t=(a[0][0]==cls)&(a[1][0]==cls);held=a[2][0]==cls;j=t&held
 # Native 20m optical class interior only; no inferred local lithic placement
 margin=distance_transform_edt(np.pad(j,1))[1:-1,1:-1]*20;mask=map_coordinates((j&(margin>=20)).astype(np.uint8),[v,u],order=0,mode='constant',cval=0)>0
 valid=mask&full;L,num=label(valid,np.ones((3,3),np.uint8));counts=np.bincount(L.ravel());counts[0]=0
 rows=[]
 for k in np.argsort(counts)[-10:][::-1]:
  if not counts[k]:continue
  Y,X=np.where(L==k);h=H[Y,X];area=int(len(h)*16);z=np.percentile(h,[5,50,95]);width=int((X.max()-X.min()+1)*4);length=int((Y.max()-Y.min()+1)*4)
  rows.append(dict(component_label=int(k),cells=int(len(h)),area_m2=area,bounding_extent_m=[width,length],native_relative_height_relief_5_95_m=float(z[2]-z[0]),median_height_source_m=float(z[1]),highest_distance_to_class_boundary_m=float(distance_transform_edt(np.pad(L==k,1))[1:-1,1:-1].max()*4),qualifies=bool(area>=10000 and min(width,length)>=80 and z[2]-z[0]>=8)))
 classes[name]=dict(first_two_cells=int(t.sum()),third_confirmed=int(j.sum()),third_agreement=float(j.sum()/max(1,t.sum())),full_native_intersection_cells=int(valid.sum()),component_count=int(num),largest=rows)
 # Exact masks for reproducible source-only screening, no user route/coordinates.
 Image.fromarray((valid.astype(np.uint8)*255)).save(d/f'cp068-{name}-qualified-mask.png')
out=dict(scope='Separate fictional scenic source screen, March2017 native 4m surface, earlier independent 8m registration, three autumn2024 20m optical classes; no present conditions or precise material placement, access, route, safety or climbing claim.',source_SHA256=acq['crop_sha256'],registered_held_MAE_m=reg['held_stable_aligned']['MAE_m'],native_margin_m=65,optical_margin_m=20,qualification='Connected area≥10000m², both projected bounding extents≥80m, measured source 5–95% relief≥8m; class not actual current or material depth. Scene candidate only if source support and later fictional visual tests qualify.',classes=classes,elapsed_s=time.monotonic()-start,peak_rss_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
(d/'cp068-scenic-source-screen.json').write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2))
