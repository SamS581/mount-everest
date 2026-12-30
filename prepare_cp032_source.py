#!/usr/bin/env /usr/bin/python3
"""Native 8m source crop and explicit stable terrain overlap/datum audit."""
from pathlib import Path
import hashlib,json,base64
from osgeo import gdal,ogr
from pyproj import Transformer
from scipy.ndimage import map_coordinates,distance_transform_edt
import numpy as np
from PIL import Image,ImageDraw
gdal.UseExceptions()
p=Path(__file__).parent;d=p/'data'
def read(s):return json.loads((d/(s+'.json')).read_text())
def decode(q,h,w,u=False):
 v=np.frombuffer(base64.b64decode(q['b64']),np.uint8).reshape(h,w,5)
 return np.ascontiguousarray(v[:,:,:2]).view('<u2' if u else '<i2').reshape(h,w).astype(np.float32)
for kind in ['aux','dem']:
 q=read('cp032-'+kind+'-range-verification');path=p/q['local_member'];assert hashlib.sha256(path.read_bytes()).hexdigest()==q['retrieved_member_sha256']
 ds=gdal.Open(str(path));assert ds.GetGeoTransform()==(480000.,8.,0.,3120000.,0.,-8.)
 # Frozen 5.8×4km native crop; source cells exactly preserved.
 win=[375,2500,725,500]
 out=d/f'cp032-nepaldtm-{kind}.tif';z=gdal.Translate(str(out),ds,srcWin=win,format='GTiff',creationOptions=['COMPRESS=DEFLATE','TILED=YES']);z=None
a=gdal.Open(str(d/'cp032-nepaldtm-aux.tif'));h=gdal.Open(str(d/'cp032-nepaldtm-dem.tif'));assert a.GetGeoTransform()==h.GetGeoTransform()
aux=a.ReadAsArray();H=h.ReadAsArray();gt=h.GetGeoTransform();ny,nx=H.shape
source=(aux[0]==1)&(aux[1]>0)&np.isfinite(H)&(H>4000)&(H<9000)
qualified=source&(aux[1]<=100)
E,N=np.meshgrid(gt[0]+(np.arange(nx)+.5)*8,gt[3]-(np.arange(ny)+.5)*8)
X,Y=Transformer.from_crs(32645,3857,always_xy=True).transform(E,N)
bounds=read('satellite-acquisition')['grid']['bounds'];merc=(bounds[2]-bounds[0])/1024;R=(bounds[3]-Y)/merc-.5;C=(X-bounds[0])/merc-.5
lod=read('lod-report');s=lod['step_m']
coarse=decode(read('lod-coarse'),256,256);inner=decode(read('lod-inner'),513,513)
V=map_coordinates(coarse,[R/4,C/4],order=1,mode='nearest')
V=np.where((R>=256)&(R<=768)&(C>=256)&(C<=768),map_coordinates(inner,[R-256,C-256],order=1,mode='nearest'),V)
west=read('west-vista-terrain');wh=decode(west,west['height'],west['width'])
V=np.where((R>=west['R0'])&(R<=west['R1'])&(C>=west['C0'])&(C<=west['C1']),map_coordinates(wh,[R-west['R0'],C-west['C0']],order=1,mode='nearest'),V)
for name in ['mountain-dem','nuptse-dem','glacier-dem']:
 q=read(name);z=decode(q,q['height'],q['width'],True)*q['height_scale']+q['height_offset']
 V=np.where((R>=q['R0'])&(R<=q['R1'])&(C>=q['C0'])&(C<=q['C1']),map_coordinates(z,[(R-q['R0'])*q['sub'],(C-q['C0'])*q['sub']],order=1,mode='nearest'),V)
# Conservative historic glacier exclusion raster on original Sentinel projection.
met=read('cp017-native-acquisition');ss=[];src=None
for date in ['2024-10-28','2024-11-07','2024-11-17']:
 f=d/'satellite-cache'/f'cp017-native-{date}-scl.tif'
 assert hashlib.sha256(f.read_bytes()).hexdigest()==met['dates'][date]['bands']['scl']['sha256'];ds=gdal.Open(str(f));src=ds;sg=ds.GetGeoTransform()
 ss.append(map_coordinates(ds.ReadAsArray(),[(Y-sg[3])/sg[5]-.5,(X-sg[0])/sg[1]-.5],order=0,mode='constant',cval=0))
ras=gdal.GetDriverByName('MEM').Create('',src.RasterXSize,src.RasterYSize,1,gdal.GDT_Byte);ras.SetProjection(src.GetProjection());ras.SetGeoTransform(src.GetGeoTransform())
rgi=ogr.Open(str(d/'rgi7-west-historical.geojson'));gdal.RasterizeLayer(ras,[1],rgi.GetLayer(),burn_values=[1]);gmask=ras.ReadAsArray()>0
buffer=distance_transform_edt(~gmask)*10.124
outside=map_coordinates(buffer,[(Y-sg[3])/sg[5]-.5,(X-sg[0])/sg[1]-.5],order=0,mode='constant',cval=0)>50
dy,dx=np.gradient(np.where(np.isfinite(H),H,0),8);slope=np.degrees(np.arctan(np.hypot(dx,dy)))
stable=qualified&outside&(ss[0]==5)&(ss[1]==5)&(ss[2]==5)&(slope<30)&(C>=256)&(C<=398)
# Spatial split on coarse 128m blocks. Residual is scene-alignment only;
# EGM2008 already known for source; no estimated geoid conversion.
train=stable&(((E//128).astype(int)+(N//128).astype(int)*3)%5!=0)
held=stable&~train
res=H-V
def stat(m):
 q=res[m];return {'count':int(m.sum()),'median_m':float(np.median(q)) if len(q) else None,'MAE_m':float(np.abs(q).mean()) if len(q) else None,'NMAD_m':float(1.4826*np.median(np.abs(q-np.median(q)))) if len(q) else None,'p95_abs_m':float(np.quantile(np.abs(q),.95)) if len(q) else None}
rep={'source_native_m':8,'source_crop_window':win,'shape':[ny,nx],'geotransform':gt,'source_1_count':int(source.sum()),'source_2_count':int((aux[0]==2).sum()),'qualified_source_1_expected_error_at_most_10m':int(qualified.sum()),'qualified_area_m2':int(qualified.sum()*64),'author_expected_error_quantiles_m':(np.quantile(aux[1][source],[0,.5,.9,.99,1])*.1).tolist(),'stable_source_proxy_training':stat(train),'stable_source_proxy_held':stat(held),'qualified_all_vs_existing_coarse_interpolation':stat(qualified),'source_epoch':'2002–2016, author adjusted strips to ICESat-2; not current conditions','datum':'EGM2008 as declared by author. Old mixed-source assets may contain local alignment offsets. Fit residual is only old-scene consistency; no geoid conversion claimed.','source_crop_checksums':{k:hashlib.sha256((d/f'cp032-nepaldtm-{k}.tif').read_bytes()).hexdigest() for k in ['aux','dem']}}
(d/'cp032-source-audit.json').write_text(json.dumps(rep,indent=2)+'\n');print(json.dumps(rep,indent=2))
# Actual source hillshade and source support, never decorative output.
light=np.array([.3,.8,.52]);n=np.stack([-dx,np.ones_like(H),dy],-1);n/=np.maximum(1.,np.linalg.norm(n,axis=-1,keepdims=True));shade=np.clip(.2+.8*np.maximum(0,n@light),0,1);img=np.uint8(255*shade);mask=np.zeros((*H.shape,3),np.uint8);mask[aux[0]==2]=[180,123,46];mask[source]=[40,100,150];mask[qualified]=[64,171,113];mask[stable]=[250,220,110]
out=Image.new('RGB',(nx*2,ny+25),(19,22,27));dr=ImageDraw.Draw(out);out.paste(Image.fromarray(img).convert('RGB'),(0,25));out.paste(Image.fromarray(mask),(nx,25));dr.text((8,5),'Actual 8m source hillshade (dated, not current)',fill='white');dr.text((nx+8,5),'green=qualified stereo; orange=GLO30 fill; yellow=bare proxy',fill='white');out.save(p/'proof/CP032-native-source-coverage.jpg',quality=93)
