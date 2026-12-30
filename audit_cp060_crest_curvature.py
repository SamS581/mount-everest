#!/usr/bin/env /usr/bin/python3
"""Audit existing actual rasterized dated high-model terrain against its
qualified native 8m source, not independent survey or present terrain."""
from pathlib import Path
import numpy as np,json,hashlib
from PIL import Image
from scipy.ndimage import distance_transform_edt,map_coordinates
from osgeo import gdal
from pyproj import Transformer
p=Path(__file__).parent;d=p/'data';gdal.UseExceptions()
s=json.load(open(d/'cp040-summit-source-audit.json'));lod=json.load(open(d/'lod-report.json'));bounds=json.load(open(d/'satellite-acquisition.json'))['grid']['bounds'];o=lod['origin_px'];step=lod['step_m'];merc=(bounds[2]-bounds[0])/1024
for n in ['dem','aux']:assert hashlib.sha256((d/f'cp040-summit-native-{n}.tif').read_bytes()).hexdigest()==s['source_crop_checksums'][n]
dem=gdal.Open(str(d/'cp040-summit-native-dem.tif'));h=dem.ReadAsArray().astype(float);gt=dem.GetGeoTransform();a=gdal.Open(str(d/'cp040-summit-native-aux.tif')).ReadAsArray()
ok=(a[0]==1)&(a[1]>0)&(a[1]<=100)&np.isfinite(h)&(h>4000)&(h<9000)
dist=distance_transform_edt(np.pad(ok,1))[1:-1,1:-1]*8;safe=ok&(dist>=48.)
# Native discrete curvature as height change over 8m projected grid;
# no derivative of class2 fill. Full source support used before any audit.
curv=np.full(h.shape,np.nan);curv[1:-1,1:-1]=np.maximum(abs(h[1:-1,2:]+h[1:-1,:-2]-2*h[1:-1,1:-1]),abs(h[2:,1:-1]+h[:-2,1:-1]-2*h[1:-1,1:-1]))
tf=Transformer.from_crs(3857,32645,always_xy=True);inv=Transformer.from_crs(32645,3857,always_xy=True)
views=json.load(open(d/'cp040-peak-native-views.json'))['highest_views'];eye=views[0];Y,X=np.indices(h.shape);E=gt[0]+(X+.5)*8;N=gt[3]-(Y+.5)*8;Mx,My=inv.transform(E,N)
x=((Mx-bounds[0])/merc-o-.5)*step;z=((bounds[3]-My)/merc-o-.5)*step
near=(np.hypot(x-eye['x'],z-eye['z'])<=1200)&safe
threshold=float(np.quantile(curv[near],.90));offset=s['scene_fixed_offset_m'];uncert=a[1]*.1
r=json.load(open(d/'cp051-multisector-mesh-report.json'));assert r['previous_native_source_footprints_exact']
archive=json.load(open(d/'cp051-coordinate-raw-archives.json'));files={f for z in archive for f in z['files']};sha={f:hashlib.sha256((p/f).read_bytes()).hexdigest() for f in files}
# Prior CP049 coordinate diagnostic geometry is exactly protected over CP040
# native footprint in CP051; the coordinate renders are not newly rerun.
viewids=[0,2,4,6,8,9]
report=[]
for k,vid in enumerate(viewids,1):
 pose=views[vid];A=[]
 for name in ['x','y','z']:
  rgb=np.asarray(Image.open(p/f'egl-cp051-peak-world-{name}-view-{k}.png').convert('RGB'),dtype=np.int32)
  q=rgb[:,:,0]*65536+rgb[:,:,1]*256+rgb[:,:,2];A.append(q)
 valid=(A[0]>0)&(A[1]>0)&(A[2]>0)
 xx,yy,zz=[b.astype(float)/16-200000 for b in A]
 em,nn=tf.transform(bounds[0]+(xx/step+o+.5)*merc,bounds[3]-(zz/step+o+.5)*merc)
 u=(em-gt[0])/8-.5;v=(nn-gt[3])/-8-.5
 def samp(array):return map_coordinates(array,[v,u],order=1,mode='constant',cval=0)
 full=valid&(samp(safe.astype(float))>.99999)&(np.hypot(xx-pose['x'],zz-pose['z'])<=1200)
 # use source high curvature class, not arbitrary screen region
 cc=samp(np.where(np.isfinite(curv),curv,0));target=samp(h)+offset-5000;dev=yy-target;high=full&(cc>=threshold);errorproxy=samp(uncert)
 def stats(mask):
  if not mask.any():return {'pixels':0}
  q=np.abs(dev[mask]);return {'pixels':int(mask.sum()),'frame_fraction':float(mask.mean()),'MAE_m':float(q.mean()),'p50_p90_p99_abs_m':np.quantile(q,[.5,.9,.99]).tolist(),'error_gt4m_pixels':int((q>4).sum()),'error_gt_author_expected_uncertainty_pixels':int((q>errorproxy[mask]).sum()),'median_expected_uncertainty_m':float(np.median(errorproxy[mask]))}
 report.append({'archived_view':k,'source_view_index':vid,'actual_full_margin_support':stats(full),'native_high_curvature_support':stats(high),'high_curvature_error_gt4m_frame_fraction':float((high&(abs(dev)>4)).mean())})
out={'scope':'Prior exact CP049 actual ray intersections over previously protected CP040 native footprint (CP051 geometry documented exact). Compare same fitting source, not ground truth or new render. No current conditions/access/route.','native_source':s['source_crop_checksums'],'coordinate_archives':archive,'coordinate_png_sha256':sha,'full_margin_m':48,'near_virtual_scene_radius_m':1200,'native_high_curvature_predeclared_quantile':.90,'physical_curvature_threshold_8m_second_difference_m':threshold,'source_high_curvature_cells':int((near&(curv>=threshold)).sum()),'views':report,'candidate_gate':'At least 1% actual frame high-curvature error >4m on two distinct cardinal and one translated view; otherwise keep current mesh. Even passed means inspect support, not automatic geometric correction.'}
out['candidate_gate_pass']=sum(t['high_curvature_error_gt4m_frame_fraction']>=.01 for t in report[:4])>=2 and any(t['high_curvature_error_gt4m_frame_fraction']>=.01 for t in report[4:])
(d/'cp060-crest-curvature-audit.json').write_text(json.dumps(out,indent=2));print(json.dumps({k:v for k,v in out.items() if k not in ('coordinate_png_sha256','coordinate_archives')},indent=2))
