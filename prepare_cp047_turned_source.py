#!/usr/bin/env /usr/bin/python3
"""Exact dated source crop selected by actual depth-tested source coverage.
No actual climbing access/current terrain claim."""
from pathlib import Path
import numpy as np,json,hashlib,binascii
from osgeo import gdal
from scipy.ndimage import distance_transform_edt
p=Path(__file__).parent;d=p/'data';gdal.UseExceptions();q=json.load(open(d/'cp047-visible-source-audit.json'));E,N=q['selected']['center_utm'];w=200
ds=[]
for k in ['dem','aux']:
 f=d/f'cp040-adjacent-{k}.tif';meta=json.load(open(d/f'cp040-adjacent-{k}-range-verification.json'));raw=f.read_bytes();assert hashlib.sha256(raw).hexdigest()==meta['retrieved_member_sha256'] and (binascii.crc32(raw)&0xffffffff)==meta['verified_zip_crc32'];ds.append(gdal.Open(str(f)))
gt=ds[0].GetGeoTransform();c=int((E-800-gt[0])/8);r=int((gt[3]-N-800)/8);assert 0<=c<c+w<=3000 and 0<=r<r+w<=3000
H=ds[0].ReadAsArray(c,r,w,w);A=ds[1].ReadAsArray(c,r,w,w);g=(gt[0]+c*8,8,0,gt[3]-r*8,0,-8)
ok=(A[0]==1)&(A[1]>0)&(A[1]<=100)&np.isfinite(H)&(H>4000)&(H<9000)
x,y=np.meshgrid(g[0]+(np.arange(w)+.5)*8,g[3]-(np.arange(w)+.5)*8);protected=np.zeros(ok.shape,bool)
for x0,y0,x1,y1,f in q['past_source_rectangles_excluded']:protected|=(x>=x0)&(x<=x1)&(y>=y0)&(y<=y1)
eligible=ok&~protected
def save(name,a,dtype):
 f=d/name;out=gdal.GetDriverByName('GTiff').Create(str(f),w,w,1 if a.ndim==2 else len(a),dtype,options=['COMPRESS=DEFLATE','PREDICTOR=2','TILED=YES']);out.SetGeoTransform(g);out.SetProjection(ds[0].GetProjection())
 for i,b in enumerate(a[None] if a.ndim==2 else a):out.GetRasterBand(i+1).WriteArray(b)
 out=None;assert np.array_equal(gdal.Open(str(f)).ReadAsArray(),a);return hashlib.sha256(f.read_bytes()).hexdigest()
hashes={'dem':save('cp047-turned-dem.tif',H,gdal.GDT_Float32),'aux':save('cp047-turned-aux.tif',A,gdal.GDT_Byte)}
report={'scope':'Dated 2002–2016 source-class1 author-adjusted HMA stereo, no actual current/access/route claim. CP045 prior source footprints conservatively protected.','source_license':'CC BY 4.0 NepalDTM https://doi.org/10.5281/zenodo.24483836','source_crop_checksums':hashes,'source_crop_shape':[w,w],'crop_geotransform':g,'native_source_m':8,'qualified_source_cells':int(ok.sum()),'qualified_fraction':float(ok.mean()),'unprotected_cells':int((~protected).sum()),'unprotected_qualified_cells':int(eligible.sum()),'unprotected_qualified_fraction':float(ok[~protected].mean()),'source_expected_error_max_m':10,'unprotected_expected_error_m_quantiles':np.percentile(A[1][eligible]/10.,[25,50,90,99]).tolist(),'scene_fixed_offset_m':-json.load(open(d/'cp032-source-audit.json'))['stable_source_proxy_training']['median_m']}
assert eligible.sum()>15000 and report['unprotected_qualified_fraction']>.85
(d/'cp047-turned-source-report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
