#!/usr/bin/env /usr/bin/python3
"""One bounded mask-first test for genuinely finer high-model crest terrain.
No actual summit access, route, current conditions, or safe support guidance."""
from pathlib import Path
import json,hashlib
import numpy as np
from PIL import Image
from osgeo import gdal,ogr,osr
from scipy.ndimage import map_coordinates,distance_transform_edt,minimum_filter
from pyproj import Transformer
gdal.UseExceptions();p=Path(__file__).parent;d=p/'data'
B=json.load(open(d/'satellite-acquisition.json'))['grid']['bounds'];log=json.load(open(d/'lod-report.json'));s=log['step_m'];o=log['origin_px'];m=(B[2]-B[0])/1024
tf=Transformer.from_crs(3857,32645,always_xy=True);inv=Transformer.from_crs(32645,3857,always_xy=True)
cam=json.load(open(d/'cp040-peak-native-views.json'))['highest_views'][0];eye=np.array([cam['x'],cam['eye'],cam['z']])
# Exact primary 8m source already selected in high model.
folder='cp040-summit-native';ds=gdal.Open(str(d/f'{folder}-dem.tif'));H=ds.ReadAsArray();gt=ds.GetGeoTransform();aux=gdal.Open(str(d/f'{folder}-aux.tif')).ReadAsArray()
qual=(aux[0]==1)&(aux[1]>0)&(aux[1]<=100)&np.isfinite(H)&(H>4000)&(H<9000)
E,N=np.meshgrid(gt[0]+(np.arange(H.shape[1])+.5)*8,gt[3]-(np.arange(H.shape[0])+.5)*8);X,Y=inv.transform(E,N)
# Native 4m source actual bounding extent.
q=json.load(open(d/'cp034-pleiades-header.json'));T=lambda k:q['tags'][str(k)]['value'];W,I=T(256)[0],T(257)[0];xx,yy,_=T(33922)[3:];bounds4=[xx,yy-4*I,xx+4*W,yy]
# Rank actual heavily supported nearby view-facing 1.8kmx2.4km scene boxes
# centered near existing high-model camera, only if independent native 8m
# support and source 4m extent. This does not encode a traversable route.
actual=[]
for i in [1,2,3]:
 a=[]
 for k in 'xyz':
  z=np.asarray(Image.open(p/f'egl-cp051-candidate-world-{k}-view-{i}.png')).astype(np.int32);a.append(((z[:,:,0]<<16)|(z[:,:,1]<<8)|z[:,:,2])/16-200000)
 Q=np.stack(a,-1);R=np.linalg.norm(Q-eye,axis=-1);e,n=tf.transform(B[0]+(Q[:,:,0]/s+o+.5)*m,B[3]-(Q[:,:,2]/s+o+.5)*m)
 u=np.floor((e-gt[0])/8).astype(int);v=np.floor((gt[3]-n)/8).astype(int);ok=(u>=0)&(u<H.shape[1])&(v>=0)&(v<H.shape[0])
 ok&=qual[np.clip(v,0,H.shape[0]-1),np.clip(u,0,H.shape[1]-1)]
 mask=(Q[:,:,1]>-1500)&(R<2000)&(e>bounds4[0])&(e<bounds4[2])&(n>bounds4[1])&(n<bounds4[3])&ok
 actual.append((e[mask],n[mask],R[mask]))
ce,cn=tf.transform(B[0]+(eye[0]/s+o+.5)*m,B[3]-(eye[2]/s+o+.5)*m)
rank=[]
for e0 in np.arange(np.floor(ce/200)*200-600,np.floor(ce/200)*200+800,200):
 for n0 in np.arange(np.floor(cn/200)*200-600,np.floor(cn/200)*200+800,200):
  box=[e0-1200,n0-900,e0+1200,n0+900]
  if box[0]<bounds4[0] or box[2]>bounds4[2] or box[1]<bounds4[1] or box[3]>bounds4[3]:continue
  if not (box[0]+100<ce<box[2]-100 and box[1]+100<cn<box[3]-100):continue
  counts=[];weights=[]
  for e,n,r in actual:
   use=(e>box[0]+30)&(e<box[2]-30)&(n>box[1]+30)&(n<box[3]-30);counts.append(int(use.sum()));weights.append(float(np.exp(-r[use]/700).sum()/max(1,np.exp(-r/700).sum())))
  score=.5*min(weights[0],weights[2])+.5*np.mean([weights[0],weights[2]])
  rank.append(dict(bounds=box,actual_counts=counts,weighted_fraction=weights,score=float(score)))
rank.sort(key=lambda r:-r['score']);best=rank[0]
# Registration-only control region is full prior CP040 native source crop,
# no wider fishing. Existing CP053 original class source files exact.
met=json.load(open(d/'cp053-high-optical-acquisition.json'));ss=[]
for date in ['2024-10-28','2024-11-07','2024-11-17']:
 f=d/'cp053-optical'/f'{date}-scl.tif';assert hashlib.sha256(f.read_bytes()).hexdigest()==met['dates'][date]['bands']['scl']['sha256']
 ds=gdal.Open(str(f));g=ds.GetGeoTransform();ss.append(map_coordinates(ds.ReadAsArray(),[(Y-g[3])/g[5]-.5,(X-g[0])/g[1]-.5],order=0,mode='constant',cval=0))
# Union historic RGI context from both verified existing region queries.
dst=osr.SpatialReference();dst.ImportFromEPSG(32645);dst.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
mem=ogr.GetDriverByName('Memory').CreateDataSource('rgi');ly=mem.CreateLayer('rgi',dst,ogr.wkbMultiPolygon)
for name in ['rgi7-west-historical.geojson','cp023-rgi7-historic.geojson']:
 src=ogr.Open(str(d/name));l=src.GetLayer();rs=l.GetSpatialRef();rs.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER);tx=osr.CoordinateTransformation(rs,dst)
 for f in l:
  q=f.GetGeometryRef().Clone();assert q.Transform(tx)==0;new=ogr.Feature(ly.GetLayerDefn());new.SetGeometry(q);ly.CreateFeature(new)
rg=gdal.GetDriverByName('MEM').Create('',H.shape[1],H.shape[0],1,gdal.GDT_Byte);rg.SetProjection(dst.ExportToWkt());rg.SetGeoTransform(gt);gdal.RasterizeLayer(rg,[1],ly,burn_values=[1]);gl=rg.ReadAsArray()>0
outside=distance_transform_edt(~gl)*8>50;stencil=minimum_filter(qual.astype(np.uint8),3)>0
dy,dx=np.gradient(np.where(qual,H,0.),8);slope=np.degrees(np.arctan(np.hypot(dx,dy)))
in4=(E>bounds4[0]+45)&(E<bounds4[2]-45)&(N>bounds4[1]+45)&(N<bounds4[3]-45)
stable=in4&stencil&(aux[1]<=80)&outside&(ss[0]==5)&(ss[1]==5)&(ss[2]==5)&(slope<30)
split=((E//128).astype(int)+(N//128).astype(int)*3)%5;train=stable&(split!=0);held=stable&(split==0)
blocks=lambda m:len(np.unique(np.stack([(E[m]//128).astype(int),(N[m]//128).astype(int)],1),axis=0))
r=dict(scope='Mask-first existing actual prior terrain scene visibility and preregistered stable-bare proxy in full prior CP040 independent native 8m source only. No true stability, current/real summit conditions or routes. No new fine DEM retrieved.',actual_eligible=[len(q[0]) for q in actual],selected_scene=best,top_candidates=rank[:5],qualified_prior_8m=int(qual.sum()),historic_glacier_cells=int(gl.sum()),three_date_bare=int(((ss[0]==5)&(ss[1]==5)&(ss[2]==5)).sum()),train=int(train.sum()),held=int(held.sum()),train_blocks=blocks(train),held_blocks=blocks(held),pass_preflight=bool(train.sum()>500 and held.sum()>100 and blocks(train)>=5 and blocks(held)>=3))
(d/'cp056-high-4m-preflight.json').write_text(json.dumps(r,indent=2));print(json.dumps(r,indent=2))
