#!/usr/bin/env /usr/bin/python3
"""Exact bounded dated 8m native source around fictional CP043 view,
from previously CRC-verified publisher tile entries. No true route/access."""
from pathlib import Path
from osgeo import gdal
from pyproj import Transformer
from scipy.ndimage import gaussian_filter,distance_transform_edt
import numpy as np,json,hashlib,binascii
p=Path(__file__).parent;d=p/'data';gdal.UseExceptions()
groups=[('north','cp032-full-','cp032-'),('south','cp040-adjacent-','cp040-adjacent-')]
sources={}
for tag,prefix,out in groups:
 ds=[]
 for k in ['dem','aux']:
  f=d/f'{prefix}{k}.tif';r=json.load(open(d/f'{out}{k}-range-verification.json'));b=f.read_bytes()
  assert hashlib.sha256(b).hexdigest()==r['retrieved_member_sha256'] and (binascii.crc32(b)&0xffffffff)==r['verified_zip_crc32'];ds.append(gdal.Open(str(f)))
 sources[tag]=ds
n,s=sources['north'],sources['south'];gt=n[0].GetGeoTransform();sg=s[0].GetGeoTransform();assert gt[0]==sg[0] and gt[1]==sg[1]==8 and gt[5]==sg[5]==-8 and gt[3]-3000*8==sg[3]
q=json.load(open(d/'cp043-glacier-views.json'))['views'][0];L=json.load(open(d/'lod-report.json'));step=L['step_m'];o=L['origin_px'];B=json.load(open(d/'satellite-acquisition.json'))['grid']['bounds'];m=(B[2]-B[0])/1024
tf=Transformer.from_crs(3857,32645,always_xy=True);e,n0=tf.transform(B[0]+(q['x']/step+o+.5)*m,B[3]-(q['z']/step+o+.5)*m)
C=int((e-gt[0])/8);R=int((gt[3]-n0)/8);rad=90;c=C-rad;r=R-rad;w=2*rad+1;h=w;assert 0<=c<c+w<=3000 and r<3000<r+h<=6000
def read(k):
 return np.concatenate([n[k].ReadAsArray(c,r,w,3000-r),s[k].ReadAsArray(c,0,w,r+h-3000)],axis=-2)
A=read(0);U=read(1);assert A.shape==(h,w) and U.shape==(2,h,w);g=(gt[0]+c*8,8,0,gt[3]-r*8,0,-8)
def save(name,a,dtype):
 f=d/name;out=gdal.GetDriverByName('GTiff').Create(str(f),w,h,1 if a.ndim==2 else len(a),dtype,options=['COMPRESS=DEFLATE','PREDICTOR=2','TILED=YES']);out.SetGeoTransform(g);out.SetProjection(n[0].GetProjection())
 for i,b in enumerate(a[None] if a.ndim==2 else a):out.GetRasterBand(i+1).WriteArray(b)
 out=None;assert np.array_equal(gdal.Open(str(f)).ReadAsArray(),a);return hashlib.sha256(f.read_bytes()).hexdigest()
hashes={'dem':save('cp045-near-dem.tif',A,gdal.GDT_Float32),'aux':save('cp045-near-aux.tif',U,gdal.GDT_Byte)}
v=(U[0]==1)&(U[1]>0)&(U[1]<=100)&np.isfinite(A)&(A>4000)&(A<9000);V=distance_transform_edt(np.pad(v,1))[1:-1,1:-1]*8
# Direct exact native overlap from older CP043 source crop.
P=gdal.Open(str(d/'cp043-native-dem.tif'));PA=gdal.Open(str(d/'cp043-native-aux.tif'));pg=P.GetGeoTransform()
X0=max(g[0],pg[0]);X1=min(g[0]+w*8,pg[0]+P.RasterXSize*8);Y0=max(g[3]-h*8,pg[3]-P.RasterYSize*8);Y1=min(g[3],pg[3])
cw,ch=int((X1-X0)/8),int((Y1-Y0)/8);assert cw>0 and ch>0
def cut(a,g):i=int((X0-g[0])/8);j=int((g[3]-Y1)/8);return a[...,j:j+ch,i:i+cw]
assert np.array_equal(cut(A,g),cut(P.ReadAsArray(),pg)) and np.array_equal(cut(U,g),cut(PA.ReadAsArray(),pg))
# Cross-archive seam no registered gap; adjacent statistical gradient not
# absolute geodetic accuracy. Compare robust vertical changes on valid cells.
ir=3000-r;seamok=v[ir-1]&v[ir];seam=np.abs(A[ir-1]-A[ir])
local=v[rad-20:rad+21,rad-20:rad+21];blur=gaussian_filter(np.where(v,A,0.),2)/np.maximum(.001,gaussian_filter(v.astype(float),2));inner=v&(V>40)
rep={'scope':'Exact dated native 2002–2016 author-adjusted HMA stereo. Same author EGM2008 dataset; inherited CP032 relative scene offset only, not absolute or current conditions. No real routes/access.','source_license':'CC BY 4.0 NepalDTM https://doi.org/10.5281/zenodo.24483836','source_crop_checksums':hashes,'source_crop_shape':[h,w],'crop_geotransform':g,'source_native_m':8,'qualified_source_cells':int(v.sum()),'qualified_fraction':float(v.mean()),'camera_center_author_expected_error_m':float(U[1,rad,rad]/10),'camera_center_source_elevation_m':float(A[rad,rad]),'camera_local_41x41_qualified_fraction':float(local.mean()),'camera_source_gap_clearance_m':float(V[rad,rad]),'source_exact_cp043_overlap_cells':cw*ch,'source_seam_crossing_qualified_pairs':int(seamok.sum()),'source_seam_adjacent_abs_height_gradient_quantiles_m':np.percentile(seam[seamok],[50,90,99]).tolist(),'interior_absolute_native_minus_16m_gaussian_quantiles_m':np.percentile(abs(A[inner]-blur[inner]),[50,90,99]).tolist(),'scene_fixed_offset_m':-json.load(open(d/'cp032-source-audit.json'))['stable_source_proxy_training']['median_m'],'source_expected_error_max_m':10}
assert v[rad,rad] and V[rad,rad]>16 and local.mean()>.9 and v.mean()>.75
(d/'cp045-source-audit.json').write_text(json.dumps(rep,indent=2)+'\n');print(json.dumps(rep,indent=2))
