#!/usr/bin/env /usr/bin/python3
"""Crop two CRC-verified published HMA 8m NepalDTM members across adjacency.
Not present summit height/conditions, no real access/route. Preserve native source.
"""
from pathlib import Path
import hashlib,binascii,json
from osgeo import gdal
from pyproj import Transformer
import numpy as np
from scipy.ndimage import gaussian_filter
import matplotlib.tri as mtri
p=Path(__file__).parent;d=p/'data';gdal.UseExceptions()
groups=[('north','cp032-full-', 'cp032-'),('south','cp040-adjacent-','cp040-adjacent-')]
sources={}
for label,prefix,out in groups:
 ds=[]
 for kind in ('dem','aux'):
  f=d/f'{prefix}{kind}.tif';rec=json.load(open(d/f'{out}{kind}-range-verification.json'));raw=f.read_bytes();assert hashlib.sha256(raw).hexdigest()==rec['retrieved_member_sha256'] and (binascii.crc32(raw)&0xffffffff)==rec['verified_zip_crc32']
  ds.append(gdal.Open(str(f)))
 sources[label]=ds
n,s=sources['north'],sources['south'];gt=n[0].GetGeoTransform();sgt=s[0].GetGeoTransform()
assert gt[0]==sgt[0] and gt[1]==sgt[1]==8 and gt[5]==sgt[5]==-8 and gt[3]+n[0].RasterYSize*gt[5]==sgt[3]
assert n[0].RasterXSize==s[0].RasterXSize==3000
lod=json.load(open(d/'lod-report.json'));st=lod['step_m'];o=lod['origin_px'];bounds=json.load(open(d/'satellite-acquisition.json'))['grid']['bounds'];merc=(bounds[2]-bounds[0])/1024
old=json.load(open(d/'cp040-peak-baseline.json'));pose=old['views'][0];px,pz=pose['x'],pose['z']
toUTM=Transformer.from_crs(3857,32645,always_xy=True);toWM=Transformer.from_crs(32645,3857,always_xy=True)
e,n0=toUTM.transform(bounds[0]+(px/st+o+.5)*merc,bounds[3]-(pz/st+o+.5)*merc)
# Bounded exact native crop 2.8km square across published tile seam.
C=int(np.floor((e-gt[0])/8));R=int(np.floor((gt[3]-n0)/8));rad=175;C0,C1=C-rad,C+rad+1;R0,R1=R-rad,R+rad+1;W=C1-C0;H=R1-R0
assert 0<=C0<C1<=3000 and 0<=R0<3000<R1<=6000
def read(k):
 A=n[k].ReadAsArray(C0,R0,W,3000-R0);B=s[k].ReadAsArray(C0,0,W,R1-3000)
 return np.concatenate([A,B],axis=-2)
dem=read(0);aux=read(1);assert dem.shape==(H,W) and aux.shape==(2,H,W)
g=(gt[0]+C0*8,8,0,gt[3]-R0*8,0,-8)
def save(name,A,dtype):
 f=d/name
 ds=gdal.GetDriverByName('GTiff').Create(str(f),W,H,1 if A.ndim==2 else A.shape[0],dtype,options=['COMPRESS=DEFLATE','PREDICTOR=2','TILED=YES'])
 ds.SetGeoTransform(g);ds.SetProjection(n[0].GetProjection())
 if A.ndim==2:ds.GetRasterBand(1).WriteArray(A)
 else:
  for i,a in enumerate(A):ds.GetRasterBand(i+1).WriteArray(a)
 ds.FlushCache();ds=None;assert np.array_equal(gdal.Open(str(f)).ReadAsArray(),A)
 return hashlib.sha256(f.read_bytes()).hexdigest()
hashes={'dem':save('cp040-summit-native-dem.tif',dem,gdal.GDT_Float32),'aux':save('cp040-summit-native-aux.tif',aux,gdal.GDT_Byte)}
valid=(aux[0]==1)&(aux[1]>0)&(aux[1]<=100)&np.isfinite(dem)&(dem>4000)&(dem<9000)
assert np.sum(valid)>50000
Rpeak,Cpeak=np.unravel_index(np.argmax(np.where(valid,dem,-1e8)),dem.shape)
E,N=np.meshgrid(g[0]+(np.arange(W)+.5)*8,g[3]-(np.arange(H)+.5)*8);X,Y=toWM.transform(E,N)
x=(X-bounds[0])/merc*st-(o+.5)*st;z=(bounds[3]-Y)/merc*st-(o+.5)*st
# Existing model exact triangles sampled at source nodes for broad 
# cross-source consistency; never force the source to official summit height.
V=np.fromfile(p/'cp038-mixed-vb.bin','<f4').reshape(-1,8);F=np.fromfile(p/'cp038-mixed-idx.bin','<u4').reshape(-1,3);col=np.fromfile(p/'cp038-mixed-color.bin',np.uint8).reshape(-1,4)
mask=(abs(V[:,0]-px)<1700)&(abs(V[:,2]-pz)<1700)&(V[:,7]==0)&(col[:,3]==0);f=F[mask[F].all(axis=1)];vertices=np.unique(f);fi=np.searchsorted(vertices,f)
tri=mtri.Triangulation(V[vertices,0],V[vertices,2],triangles=fi[:,[0,2,1]])
interp=mtri.LinearTriInterpolator(tri,V[vertices,1]+5000)
oldH=interp(x,z);ok=valid&~np.ma.getmaskarray(oldH)
off=-json.load(open(d/'cp032-source-audit.json'))['stable_source_proxy_training']['median_m']
def masked(A,M,sd):
 return gaussian_filter(np.where(M,A,0.),sd)/np.maximum(gaussian_filter(M.astype(float),sd),.001)
broad=masked(dem+off,valid,1.5);ref=masked(oldH.filled(0),ok,1.5)
smoothok=ok&(gaussian_filter(ok.astype(float),1.5)>.99)
res=broad[smoothok]-ref[smoothok]
report={'scope':'Two native 8m published 2002–2016 NepalDTM source tiles across exact adjacency, no precise actual summit/current conditions or ascent access claim.',
 'sources':{'north':'E0480N3096','south':'E0480N3072','north_member_crc_verified':True,'south_member_crc_verified':True},
 'datum':'Author EGM2008; use existing CP032 fixed relative scene offset only, not geodetic datum conversion or official peak adjustment.',
 'crop_shape':[H,W],'crop_geotransform':g,'source_crop_checksums':hashes,'qualified_source_cells':int(valid.sum()),'qualified_fraction':float(valid.mean()),'native_source_m':8,'source_expected_error_max_m':10,
 'published_source_crop_peak_m':float(dem[Rpeak,Cpeak]),'published_source_peak_expected_error_m':float(aux[1,Rpeak,Cpeak]/10.),'scene_fixed_offset_m':off,'source_peak_model_world_xz':[float(x[Rpeak,Cpeak]),float(z[Rpeak,Cpeak])],
 'official_2020_snow_height_m':8848.86,'source_peak_difference_from_official_m':8848.86-float(dem[Rpeak,Cpeak]),'prior_model_peak_m':old['highest_existing_model_elevation_m'],'common_bandwidth_comparison':{'samples':int(smoothok.sum()),'median_difference_m':float(np.median(res)),'MAE_m':float(np.mean(abs(res))),'p95_abs_m':float(np.percentile(abs(res),95)),'correlation':float(np.corrcoef(broad[smoothok],ref[smoothok])[0,1])},'selection':'candidate optional native geographic study only'}
assert report['common_bandwidth_comparison']['correlation']>.95
(d/'cp040-summit-source-audit.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2),flush=True)
