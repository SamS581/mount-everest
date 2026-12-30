#!/usr/bin/env /usr/bin/python3
"""Stable-proxy independent sensor alignment, exact source mask, dated only."""
from pathlib import Path
import hashlib,json
import numpy as np
from osgeo import gdal,ogr
from pyproj import Transformer
from scipy.ndimage import map_coordinates,distance_transform_edt,gaussian_filter
from PIL import Image,ImageDraw
p=Path(__file__).parent;d=p/'data';gdal.UseExceptions()
def sha(x):return hashlib.sha256(x.read_bytes()).hexdigest()
def read(x):return json.load(open(d/(x+'.json')))
q=read('cp034-pleiades-crop-acquisition');f=d/'cp034-pleiades-2017-crop.tif';assert sha(f)==q['crop_sha256']
pd=gdal.Open(str(f));P=pd.ReadAsArray();pg=pd.GetGeoTransform();valid=np.isfinite(P)&(P>4000)&(P<9000)
# Actual 8m independent stereo surface, not Copernicus fill.
r=read('cp032-source-audit')
for k in ['aux','dem']:assert sha(d/f'cp032-nepaldtm-{k}.tif')==r['source_crop_checksums'][k]
hd=gdal.Open(str(d/'cp032-nepaldtm-dem.tif'));H=hd.ReadAsArray();hg=hd.GetGeoTransform()
Haux=gdal.Open(str(d/'cp032-nepaldtm-aux.tif')).ReadAsArray();hv=np.isfinite(H)&(H>4000)&(H<9000)&(Haux[0]==1)&(Haux[1]>0)&(Haux[1]<=80)
E,N=np.meshgrid(hg[0]+(np.arange(H.shape[1])+.5)*8,hg[3]-(np.arange(H.shape[0])+.5)*8)
# Only full source-supported interior, and physical low-slope bare proxy.
q0=(N-pg[3])/pg[5]-.5;p0=(E-pg[0])/pg[1]-.5
srcdist=distance_transform_edt(np.pad(valid,1))[1:-1,1:-1]*4
floor=map_coordinates(srcdist,[q0,p0],order=1,mode='constant',cval=0)>45
X,Y=Transformer.from_crs(32645,3857,always_xy=True).transform(E,N)
met=read('cp017-native-acquisition');ss=[];src=None
for date in ['2024-10-28','2024-11-07','2024-11-17']:
 f=d/'satellite-cache'/f'cp017-native-{date}-scl.tif';assert sha(f)==met['dates'][date]['bands']['scl']['sha256'];src=gdal.Open(str(f));sg=src.GetGeoTransform()
 ss.append(map_coordinates(src.ReadAsArray(),[(Y-sg[3])/sg[5]-.5,(X-sg[0])/sg[1]-.5],order=0,mode='constant',cval=0))
rg=gdal.GetDriverByName('MEM').Create('',src.RasterXSize,src.RasterYSize,1,gdal.GDT_Byte);rg.SetProjection(src.GetProjection());rg.SetGeoTransform(sg)
rgi=ogr.Open(str(d/'rgi7-west-historical.geojson'));gdal.RasterizeLayer(rg,[1],rgi.GetLayer(),burn_values=[1])
buffer=distance_transform_edt(~(rg.ReadAsArray()>0))*10.124
outside=map_coordinates(buffer,[(Y-sg[3])/sg[5]-.5,(X-sg[0])/sg[1]-.5],order=0,mode='constant',cval=0)>50
dy,dx=np.gradient(np.where(np.isfinite(H),H,0.),8);slope=np.degrees(np.arctan(np.hypot(dx,dy)))
stable=floor&hv&outside&(ss[0]==5)&(ss[1]==5)&(ss[2]==5)&(slope<30)
train=stable&(((E//128).astype(int)+(N//128).astype(int)*3)%5!=0);held=stable&~train
assert train.sum()>500 and held.sum()>100,(int(train.sum()),int(held.sum()))
# 4m DEM convolved only for comparison to 8m source, not in scene raster.
M=valid.astype(np.float32);Ps=gaussian_filter(np.where(valid,P,0.),.8)/np.maximum(.001,gaussian_filter(M,.8))
def sample(u,v,dx,dy):
 return map_coordinates(Ps,[u-dy/4,v+dx/4],order=1,mode='constant',cval=np.nan)-H[(train if len(u)==train.sum() else held)] # not used below
def residual(mask,dx,dy):
 pp=map_coordinates(Ps,[q0[mask]-dy/4,p0[mask]+dx/4],order=1,mode='constant',cval=np.nan)
 return pp-H[mask]
def stat(q):
 return {'count':int(len(q)),'median_m':float(np.median(q)),'MAE_m':float(np.abs(q).mean()),'NMAD_m':float(1.4826*np.median(np.abs(q-np.median(q)))),'p95_abs_m':float(np.quantile(np.abs(q),.95))}
grid=[]
for dx0 in range(-16,17,4):
 for dy0 in range(-16,17,4):
  a=residual(train,dx0,dy0);med=float(np.median(a));loss=float(np.abs(a-med).mean());grid.append((loss,dx0,dy0,med))
grid.sort()
_,Xoff,Yoff,med=grid[0]
zero=residual(train,0,0);zeroMed=float(np.median(zero))
hold=residual(held,Xoff,Yoff);hzero=residual(held,0,0)
# Only promote horizontal shift with demonstrated reserved spatial gain,
# no global location correction or glacier change interpretation.
if np.abs(hold-med).mean() >= np.abs(hzero-zeroMed).mean()*.99:
 Xoff=Yoff=0;med=zeroMed;hold=hzero
full=floor&hv;pp=map_coordinates(Ps,[q0-Yoff/4,p0+Xoff/4],order=1,mode='constant',cval=np.nan)
res=pp-H-med
# Registration evidence. Source raw remains unchanged and true data relief
# compared rather than judging source-date elevation change.
record={'training_bare_stable_proxy':stat(residual(train,Xoff,Yoff)-med),'held_bare_stable_proxy_aligned':stat(hold-med),'held_bare_stable_proxy_unaligned':stat(hzero),'held_vertical_only':stat(hzero-zeroMed),'fitted_horizontal_source_sampling_shift_m':[Xoff,Yoff],'fitted_vertical_P_minus_NepalDTM_m':med,'cp032_scene_offset_m':-r['stable_source_proxy_training']['median_m'],'source_4m_valid_samples':int(valid.sum()),'source_4m_valid_area_m2':int(valid.sum()*16),'native_8m_independently_qualified_overlap':stat(res[full]),'source_dates':'2017-03-23 Pléiades vs 2002–2016 adjusted HMA stereo, 2024 optical bare proxy only','vertical_reference':'Independent old HMA relative registration; no geoid transformation or confirmed geological stability. Native source raw retained.','selected_for_source_geometry_test':bool(train.sum()>500 and held.sum()>100 and np.abs(hold-med).mean()<12 and abs(Xoff)<=16 and abs(Yoff)<=16)}
(d/'cp034-source-alignment-report.json').write_text(json.dumps(record,indent=2)+'\n');print(json.dumps(record,indent=2))
# Actual source relief detail and conservative residual support, no fake color.
dyp,dxp=np.gradient(np.where(valid,P,0.),4);nn=np.stack([-dxp,np.ones_like(P),dyp],-1);nn/=np.maximum(1,np.linalg.norm(nn,axis=-1,keepdims=True));shade=np.uint8(np.clip(.17+.83*np.maximum(nn@np.array([.3,.8,.52]),0),0,1)*255);shade[~valid]=0
qmask=np.zeros((*H.shape,3),np.uint8);qmask[full]=[55,130,185];qmask[stable]=[242,204,80];qmask[held]=[90,217,130]
out=Image.new('RGB',(P.shape[1],P.shape[0]+34),(19,22,27));dr=ImageDraw.Draw(out);out.paste(Image.fromarray(shade).convert('RGB'),(0,30));dr.text((8,7),'Native 4m Pleiades source hillshade, 23 March 2017; shaded source, not photograph',fill='white');out.save(p/'proof/CP034-2017-native-source-hillshade.jpg',quality=94)
