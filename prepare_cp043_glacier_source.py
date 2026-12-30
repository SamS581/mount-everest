#!/usr/bin/env /usr/bin/python3
"""Native dated glacier landform from verified open data, fictional scenic only."""
from pathlib import Path
from osgeo import gdal,ogr,osr
from scipy.ndimage import gaussian_filter
from pyproj import Transformer
import numpy as np,json,hashlib,binascii
p=Path(__file__).parent;d=p/'data';gdal.UseExceptions()
ds=[]
for kind in ['dem','aux']:
 f=d/f'cp040-adjacent-{kind}.tif';r=json.load(open(d/f'cp040-adjacent-{kind}-range-verification.json'));b=f.read_bytes()
 assert hashlib.sha256(b).hexdigest()==r['retrieved_member_sha256'] and (binascii.crc32(b)&0xffffffff)==r['verified_zip_crc32']
 ds.append(gdal.Open(str(f)))
gt=ds[0].GetGeoTransform()
# Freeze source crop around the target landform from native source survey,
# not pixels. Exact 8m source samples, no resampling.
E,N=486500,3094500;size=350
c=int((E-size*4-gt[0])/8);r=int((gt[3]-N-size*4)/8)
ng=(gt[0]+c*8,8,0,gt[3]-r*8,0,-8)
A=ds[0].ReadAsArray(c,r,size,size);B=ds[1].ReadAsArray(c,r,size,size)
assert A.shape==(size,size) and B.shape==(2,size,size)
v=(B[0]==1)&(B[1]>0)&(B[1]<=100)&np.isfinite(A)&(A>4000)&(A<9000)
# Dated outline only; no inference of contemporaneous ice cover.
q=json.load(open(d/'rgi7-west-historical.geojson'));f=[x for x in q['features'] if x['properties']['glac_name']=='Khumbu Glacier'][0]
g=ogr.CreateGeometryFromJson(json.dumps(f['geometry']));s=osr.SpatialReference();s.ImportFromEPSG(3857);u=osr.SpatialReference();u.ImportFromEPSG(32645);g.Transform(osr.CoordinateTransformation(s,u))
m=gdal.GetDriverByName('MEM').Create('',size,size,1,gdal.GDT_Byte);m.SetGeoTransform(ng);m.SetProjection(u.ExportToWkt())
vd=ogr.GetDriverByName('Memory').CreateDataSource('m');l=vd.CreateLayer('m',srs=u);feat=ogr.Feature(l.GetLayerDefn());feat.SetGeometry(g);l.CreateFeature(feat);gdal.RasterizeLayer(m,[1],l,burn_values=[1]);M=m.ReadAsArray().astype(bool)
def save(name,a,dtype):
 file=d/name;out=gdal.GetDriverByName('GTiff').Create(str(file),size,size,1 if a.ndim==2 else len(a),dtype,options=['COMPRESS=DEFLATE','PREDICTOR=2','TILED=YES']);out.SetGeoTransform(ng);out.SetProjection(ds[0].GetProjection())
 for i,b in enumerate(a[None] if a.ndim==2 else a):out.GetRasterBand(i+1).WriteArray(b)
 out=None;assert np.array_equal(gdal.Open(str(file)).ReadAsArray(),a);return hashlib.sha256(file.read_bytes()).hexdigest()
hashes={'dem':save('cp043-native-dem.tif',A,gdal.GDT_Float32),'aux':save('cp043-native-aux.tif',B,gdal.GDT_Byte),'historic_outline':save('cp043-rgi1999-mask.tif',M.astype(np.uint8),gdal.GDT_Byte)}
# Statistical texture evidence: only strongly supported source interior,
# compare native to common-bandwidth, not independent truth or crevasse dimensions.
w=gaussian_filter(v.astype(float),2)
smooth=gaussian_filter(np.where(v,A,0.),2)/np.maximum(w,.001)
ok=v&M&(w>.999);relief=np.abs(A[ok]-smooth[ok])
report={'scope':'Dated 2002–2016 stereo landform; historical RGI polygon acquired 1999-04-27 is separate geographic context, not same-date ice or current conditions/access. No real route or crevasse survey.','source_license':'NepalDTM v2.1 CC BY 4.0 https://doi.org/10.5281/zenodo.24483836; RGI v7 CC BY 4.0 (prior verified source)','source_crop_checksums':hashes,'source_crop_window':[c,r,size,size],'crop_geotransform':ng,'native_source_m':8,'source_expected_error_max_m':10,'qualified_source_cells':int(v.sum()),'qualified_fraction':float(v.mean()),'historic_polygon_cells':int(M.sum()),'qualified_historic_polygon_cells':int((M&v).sum()),'qualified_historic_polygon_fraction':float(v[M].mean()),'interior_native_minus_16m_gaussian_absolute_quantiles_m':np.percentile(relief,[50,90,99]).tolist(),'interior_samples':int(ok.sum()),'scene_fixed_offset_m':-json.load(open(d/'cp032-source-audit.json'))['stable_source_proxy_training']['median_m']}
assert report['qualified_fraction']>.75 and report['qualified_historic_polygon_fraction']>.8
(d/'cp043-source-audit.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
