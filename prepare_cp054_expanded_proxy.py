#!/usr/bin/env /usr/bin/python3
"""Local independent source registration feasibility before finer DEM fetch.
No claim of geological stability; dated three-scene optical bare proxy outside
historical mapped glaciers, no current conditions or real route advice."""
from pathlib import Path
import hashlib,json
import numpy as np
from scipy.ndimage import map_coordinates,distance_transform_edt,minimum_filter
from osgeo import gdal,ogr,osr
gdal.UseExceptions();gdal.SetConfigOption('GDAL_DISABLE_READDIR_ON_OPEN','EMPTY_DIR');gdal.SetConfigOption('CPL_VSIL_CURL_ALLOWED_EXTENSIONS','.tif');gdal.SetConfigOption('GDAL_HTTP_MAX_RETRY','2')
p=Path(__file__).parent;d=p/'data';B=[483800.,3094100.,486800.,3096900.];refs=json.load(open(d/'cp017-native-acquisition.json'))
dates=['2024-10-28','2024-11-07','2024-11-17'];out=d/'cp054-scl-expanded';out.mkdir(exist_ok=True)
rec=dict(scope='Three separate dated 2024 native 20m class crops as stable-bare proxy only, against 2002–16 independent 8m HMA. Not current, no verified bedrock permanence.',credit=refs['credit'],license=refs['license'],bounds_utm45N=B,dates={})
for date in dates:
 f=out/f'{date}-scl.tif';assets=refs['dates'][date]['bands']['scl']['assets']
 if not f.exists():
  ds=gdal.Warp(str(f),['/vsicurl/'+a['href'] for a in assets],format='GTiff',dstSRS='EPSG:32645',outputBounds=B,width=150,height=140,resampleAlg='near',overviewLevel='NONE',warpMemoryLimit=16,multithread=False,creationOptions=['COMPRESS=DEFLATE']);assert ds;ds=None
 ds=gdal.Open(str(f));arr=ds.ReadAsArray();rec['dates'][date]=dict(sha256=hashlib.sha256(f.read_bytes()).hexdigest(),bytes=f.stat().st_size,assets=assets,counts={str(k):int(v) for k,v in zip(*np.unique(arr,return_counts=True))});print(date,rec['dates'][date]['counts'],flush=True)
(d/'cp054-expanded-proxy-acquisition.json').write_text(json.dumps(rec,indent=2))
# Union all previously committed independent DEM samples without duplicate
# contribution. Exact shared pixel values in prior source crop overlaps.
x0=np.floor(B[0]/8)*8;y0=np.ceil(B[3]/8)*8;W=int(np.ceil((B[2]-x0)/8));H=int(np.ceil((y0-B[1])/8));E,N=np.meshgrid(x0+(np.arange(W)+.5)*8,y0-(np.arange(H)+.5)*8)
D=np.full((H,W),np.nan,np.float32);err=np.full((H,W),65535,np.uint16);overlap=0;max_delta=0
for k in ['cp032-nepaldtm','cp043-native','cp045-near','cp047-turned']:
 f=d/f'{k}-dem.tif';ds=gdal.Open(str(f));z=ds.ReadAsArray();gt=ds.GetGeoTransform();aux=gdal.Open(str(d/f'{k}-aux.tif')).ReadAsArray()
 valid=(aux[0]==1)&(aux[1]>0)&(aux[1]<=100)&np.isfinite(z)&(z>4000)&(z<9000)
 xx=np.floor((E-gt[0])/8).astype(int);yy=np.floor((gt[3]-N)/8).astype(int);ok=(xx>=0)&(xx<z.shape[1])&(yy>=0)&(yy<z.shape[0]);ix=np.clip(xx,0,z.shape[1]-1);iy=np.clip(yy,0,z.shape[0]-1);ok&=valid[iy,ix]
 existing=ok&np.isfinite(D);overlap+=existing.sum()
 if existing.any():max_delta=max(max_delta,float(np.max(abs(D[existing]-z[iy[existing],ix[existing]]))))
 # Overlapping source products should have exact same values; reject if not.
 assert max_delta<.001
 D[ok]=z[iy[ok],ix[ok]];err[ok]=aux[1,iy[ok],ix[ok]]
S=[]
for date in dates:
 ds=gdal.Open(str(out/f'{date}-scl.tif'));gt=ds.GetGeoTransform();S.append(map_coordinates(ds.ReadAsArray(),[(N-gt[3])/gt[5]-.5,(E-gt[0])/gt[1]-.5],order=0,mode='constant',cval=0))
# Reproject historical RGI polygons explicitly to local projected CRS.
rgi=ogr.Open(str(d/'rgi7-west-historical.geojson'));layer=rgi.GetLayer();dst=osr.SpatialReference();dst.ImportFromEPSG(32645);src=layer.GetSpatialRef();src.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER);dst.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER);tx=osr.CoordinateTransformation(src,dst)
mem=ogr.GetDriverByName('Memory').CreateDataSource('rgi');ly=mem.CreateLayer('rgi',dst,ogr.wkbMultiPolygon)
for feat in layer:
 geom=feat.GetGeometryRef().Clone();assert geom.Transform(tx)==0;fo=ogr.Feature(ly.GetLayerDefn());fo.SetGeometry(geom);ly.CreateFeature(fo)
rg=gdal.GetDriverByName('MEM').Create('',W,H,1,gdal.GDT_Byte);rg.SetProjection(dst.ExportToWkt());gt=(x0,8,0,y0,0,-8);rg.SetGeoTransform(gt);gdal.RasterizeLayer(rg,[1],ly,burn_values=[1]);ice=rg.ReadAsArray()>0
outside=distance_transform_edt(~ice)*8>50
full=np.isfinite(D);stencil=minimum_filter(full.astype(np.uint8),3)>0
dy,dx=np.gradient(np.where(full,D,0),8);slope=np.degrees(np.arctan(np.hypot(dx,dy)))
stable=stencil&(err<=80)&outside&(S[0]==5)&(S[1]==5)&(S[2]==5)&(slope<30)&(E>B[0]+45)&(E<B[2]-45)&(N>B[1]+45)&(N<B[3]-45)
split=((E//128).astype(int)+(N//128).astype(int)*3)%5
train=stable&(split!=0);held=stable&(split==0)
blocks=lambda m:len(np.unique(np.stack([(E[m]//128).astype(int),(N[m]//128).astype(int)],1),axis=0))
r=dict(scope='Mask-only independent-local source relative registration preflight, before evaluating finer 2017 DEM. Historical RGI and 2024 optical bare proxy do not establish actual stable geology/current state.',grid_gt=gt,shape=[H,W],native_8m_qualified=int(full.sum()),overlap_samples_exact=int(overlap),overlap_max_m=max_delta,historical_ice_cells=int(ice.sum()),three_date_bare_cells=int(((S[0]==5)&(S[1]==5)&(S[2]==5)).sum()),preflight_train=int(train.sum()),preflight_held=int(held.sum()),train_blocks=blocks(train),held_blocks=blocks(held),pass_preflight=bool(train.sum()>500 and held.sum()>100 and blocks(train)>=5 and blocks(held)>=3))
# Local 8m array and masks are reproducible from original crops; small exact
# compressed working file for subsequent registration, not distributed terrain.
np.savez_compressed(d/'cp054-expanded-preflight-8m.npz',D=D,err=err,stable=stable,train=train,held=held,E=E,N=N,gt=np.array(gt),outside=outside)
(d/'cp054-expanded-proxy-report.json').write_text(json.dumps(r,indent=2));print(json.dumps(r,indent=2))
