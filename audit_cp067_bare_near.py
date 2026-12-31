#!/usr/bin/env python3
"""Source-only screen using prior CP047 actual forward rays and exact CP054
qualified source mask. CP054 geometry/eye changed later: this is a preflight
not actual CP054 pixel registration or present conditions/real access."""
from pathlib import Path
import numpy as np,json,hashlib,resource,time
from PIL import Image
from scipy.ndimage import distance_transform_edt,map_coordinates
from osgeo import gdal
from pyproj import Transformer
p=Path('.');d=p/'data';gdal.UseExceptions();start=time.monotonic()
def sha(f):return hashlib.file_digest(f.open('rb'),'sha256').hexdigest()
lod=json.load(open(d/'lod-report.json'));bounds=json.load(open(d/'satellite-acquisition.json'))['grid']['bounds'];o=lod['origin_px'];step=lod['step_m'];merc=(bounds[2]-bounds[0])/1024
acq=json.load(open(d/'cp054-pleiades-crop-acquisition.json'));gt=acq['native_geotransform'];reg=json.load(open(d/'cp054-source-alignment-report.json'));assert reg['held_stable_aligned']['MAE_m']<2
Xoff,Yoff=reg['fitted_horizontal_source_sampling_shift_m']
q=np.array(Image.open(d/'cp054-qualified-native-mask.png').convert('L'))>127;assert int(q.sum())==230392
margin=distance_transform_edt(np.pad(q,1))[1:-1,1:-1]*4;full=q&(margin>=65)
scl=[];decl=json.load(open(d/'cp054-stable-proxy-acquisition.json'))
for date in ['2024-10-28','2024-11-07','2024-11-17']:
 path=d/f'cp054-scl/{date}-scl.tif';assert sha(path)==decl['dates'][date]['sha256'];f=gdal.Open(str(path));scl.append((f.ReadAsArray(),f.GetGeoTransform()))
assert all(x[1]==scl[0][1] and x[0].shape==scl[0][0].shape for x in scl)
sg=scl[0][1];a,b,c=[x[0] for x in scl];train=(a==5)&(b==5);held=c==5;stable=train&held
bareMargin=distance_transform_edt(np.pad(stable,1))[1:-1,1:-1]*20
stableFull=stable&(bareMargin>=20)
snow=(a==11)&(b==11)&(c==11)
tf=Transformer.from_crs(3857,32645,always_xy=True);views=json.load(open(d/'cp047-turn-views.json'))['views']
rows=[]
for i in range(1,4):
 pose=views[i-1];X=[];mask=[]
 for name in 'xyz':
  z=np.array(Image.open(p/f'egl-cp047-world-{name}-view-{i}.png').convert('RGB'),np.int32);n=(z[:,:,0]<<16)|(z[:,:,1]<<8)|z[:,:,2];mask.append(n>0);X.append((n/16-200000).astype(np.float32))
 x,y,z=X;valid=mask[0]&mask[1]&mask[2];dist=np.sqrt((x-pose['x'])**2+(y-pose['eye'])**2+(z-pose['z'])**2)
 near=valid&(dist>15)&(dist<=250)
 e,n=tf.transform(bounds[0]+(x.astype(float)/step+o+.5)*merc,bounds[3]-(z.astype(float)/step+o+.5)*merc)
 u=(e+Xoff-gt[0])/4-.5;v=(n+Yoff-gt[3])/-4-.5
 qualified=(map_coordinates(full.astype(np.float32),[v,u],order=1,mode='constant',cval=0)>.99999)
 u=(e-sg[0])/sg[1]-.5;v=(n-sg[3])/sg[5]-.5
 def sample(m):return map_coordinates(m.astype(np.float32),[v,u],order=0,mode='constant',cval=0)>.5
 tr=near&qualified&sample(train);ho=tr&sample(held);bare=near&qualified&sample(stableFull);snowpix=near&qualified&sample(snow)
 count=int(near.sum());nBare=int(bare.sum());row=dict(view=i,near_pixels=count,fully_source_qualified=int((near&qualified).sum()),training_bare_pixels=int(tr.sum()),held_bare_agreement=float(ho.sum()/max(1,tr.sum())),three_date_bare_interior=nBare,bare_near_fraction=nBare/max(1,count),bare_frame_fraction=float(bare.mean()),three_date_snow=int(snowpix.sum()))
 rows.append(row);print(row,flush=True)
passed=all(r['bare_frame_fraction']>=.02 and r['bare_near_fraction']>=.1 and r['held_bare_agreement']>=.8 for r in rows)
out=dict(scope='Prior CP047 actual three forward ray support preflight against exact CP054 later 2017 4m geometry qualification and separately dated 2024 optical classes. Not actual CP054 pose/ray match, current condition, actual material/rock position, or safe access.',source_registration_held_MAE_m=reg['held_stable_aligned']['MAE_m'],near_distance_bounds_m=[15,250],qualified_source_margin_m=65,optical_class='SCL5 first two source dates + entire third date confirmation, class not measured submeter lithology',training_bare_cells=int(train.sum()),held_bare_agreement=float((train&held).sum()/max(1,train.sum())),three_date_bare_cells=int(stable.sum()),source_full_margin_cells=int(full.sum()),three_date_snow_cells=int(snow.sum()),views=rows,gate='All three actual prior forward views: ≥2% frame and ≥10% near fully qualified corroborated bare; ≥80% held agreement. If failed, no texture/mesh candidate.',candidate_gate_pass=bool(passed),elapsed_s=time.monotonic()-start,peak_rss_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
(d/'cp067-bare-near-source-screen.json').write_text(json.dumps(out,indent=2))
