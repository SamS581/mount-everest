#!/usr/bin/env /usr/bin/python3
"""Actual dated two-method ice-class support vs prior 8m actual ray evidence
and qualified separate March2017 4m geometry. Map classes not cliff survey.
No real local conditions, access, safe terrain, route or navigation guidance."""
from pathlib import Path
import json,hashlib,zipfile
from osgeo import gdal,ogr,osr
import numpy as np
from scipy.ndimage import distance_transform_edt,map_coordinates
from pyproj import Transformer
from PIL import Image
p=Path(__file__).parent;d=p/'data';gdal.UseExceptions()
meta=json.load(open(d/'cp057-ice-class-acquisition.json'));z=d/'cp057-source/FINAL_OUTLINES.zip';assert hashlib.sha256(z.read_bytes()).hexdigest()==meta['archive_sha256']
# Use OGR's read-only zipped layer support; no unrelated data extracted.
base=f'/vsizip/{z}/FINAL_OUTLINES/Khumbu_2016_05/'
paths={'aoi':'Khumbu_AOI.shp','Pcliff':'Khumbu_pleiades_SC_2016_05_16/Cliff_poly.shp','Scliff':'Khumbu_sentinel2_LSUs_2016_05_23/Cliff_poly.shp','Ppond':'Khumbu_pleiades_SC_2016_05_16/Pond_poly.shp','Spond':'Khumbu_sentinel2_LSUs_2016_05_23/Pond_poly.shp'}
B=json.load(open(d/'cp054-visible-crop-audit.json'))['selected']['bounds'];step=2.;W=int((B[2]-B[0])/step);H=int((B[3]-B[1])/step);gt=(B[0],step,0,B[3],0,-step)
dst=osr.SpatialReference();dst.ImportFromEPSG(32645);dst.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
maps={};details={}
for k,path in paths.items():
 s=ogr.Open(base+path);assert s is not None;ly=s.GetLayer();crs=ly.GetSpatialRef();crs.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
 mem=ogr.GetDriverByName('Memory').CreateDataSource('tmp');o=mem.CreateLayer(k,dst,ogr.wkbMultiPolygon)
 tr=osr.CoordinateTransformation(crs,dst);area=0.;count=0;missing=0
 for feat in ly:
  q=feat.GetGeometryRef()
  if q is None:missing+=1;continue
  geom=q.Clone();assert geom.Transform(tr)==0
  # Data-derived actual polygon type, original classification, not reconstructed surface.
  f=ogr.Feature(o.GetLayerDefn());f.SetGeometry(geom);o.CreateFeature(f);area+=geom.GetArea();count+=1
 r=gdal.GetDriverByName('MEM').Create('',W,H,1,gdal.GDT_Byte);r.SetProjection(dst.ExportToWkt());r.SetGeoTransform(gt);gdal.RasterizeLayer(r,[1],o,burn_values=[1]);maps[k]=r.ReadAsArray()>0;details[k]=dict(total_published_features=count,null_geometry_features=missing,total_projected_area_m2=area,scene_cells=int(maps[k].sum()),scene_area_m2=int(maps[k].sum()*4))
# 10m tolerance for independently coarser source classification, not registration warp.
P=maps['Pcliff']&maps['aoi'];S=maps['Scliff']&maps['aoi'];Pd=maps['Ppond']|maps['Spond'];nearS=distance_transform_edt(~S)*step<=10.
both=P&S;cor=P&nearS&~(distance_transform_edt(~Pd)*step<=4.)
E,N=np.meshgrid(gt[0]+(np.arange(W)+.5)*step,gt[3]-(np.arange(H)+.5)*step)
D=gdal.Open(str(d/'cp054-pleiades-2017-control-crop.tif'));A=D.ReadAsArray();g=D.GetGeoTransform();Q=json.load(open(d/'cp054-source-alignment-report.json'));dx,dy=Q['fitted_horizontal_source_sampling_shift_m'];valid=np.asarray(Image.open(d/'cp054-qualified-native-mask.png'))>0
u=(E+dx-g[0])/4-.5;v=(N+dy-g[3])/-4-.5
dy0,dx0=np.gradient(np.where((A>4000)&(A<9000),A,0),4);slope=np.degrees(np.arctan(np.hypot(dx0,dy0)))
support=map_coordinates(valid.astype(float),[v,u],order=1,mode='constant',cval=0)>.99999
sl=map_coordinates(slope,[v,u],order=1,mode='constant',cval=0)
# Steep cutoff 20 degrees, authors explicitly say shallow patches included;
# avoid claiming exact cliff geometry and classify only supported exposed-ice
# surface. Conservative pass requires actual visible area with real relief.
ice=cor&support&(sl>=20)
r=dict(scope='2016 Pléiades 2m SC cliff class polygons corroborated within 10m by 2016 Sentinel2 LSU-s method, exclude pond-adjacent ≤4m, actual separately dated March2017 native4m qualified geometry slope≥20 degrees. Class evidence, not mapped cliff exact shape or current conditions. Prior actual CP047 ray hits used only for visibility preflight; no CP054 coordinate actuals yet.',grid_gt=gt,size=[W,H],source_features=details,source_Pcliff_cells=int(P.sum()),source_Scliff_cells=int(S.sum()),exact_dual_overlap=int(both.sum()),exact_overlap_IoU=float(both.sum()/max(1,(P|S).sum())),source_Pcliff_corroborated_near_S_cells=int(cor.sum()),qualified_steep_ice_cells=int(ice.sum()),qualified_steep_ice_area_m2=int(ice.sum()*4),qualified_model_slope_quantiles_deg=np.percentile(sl[ice],[10,50,90]).tolist() if ice.any() else [],actual_prior_visibility=[])
lod=json.load(open(d/'lod-report.json'));b=json.load(open(d/'satellite-acquisition.json'))['grid']['bounds'];merc=(b[2]-b[0])/1024;T=Transformer.from_crs(3857,32645,always_xy=True);views=json.load(open(d/'cp047-turn-views.json'))['views']
for j,tag,i in [(0,'world',1),(1,'world',2),(2,'world',3),(3,'candidate-world',1)]:
 a=[]
 for ax in 'xyz':
  q=np.asarray(Image.open(p/f'egl-cp047-{tag}-{ax}-view-{i}.png')).astype(np.int32);a.append(((q[:,:,0]<<16)|(q[:,:,1]<<8)|q[:,:,2])/16-200000)
 J=np.stack(a,-1);V=views[j];D0=np.linalg.norm(J-np.array([V['x'],V['eye'],V['z']]),axis=-1);e,n=T.transform(b[0]+(J[:,:,0]/lod['step_m']+511.5)*merc,b[3]-(J[:,:,2]/lod['step_m']+511.5)*merc)
 x=np.floor((e-gt[0])/2).astype(int);y=np.floor((gt[3]-n)/2).astype(int);ok=(J[:,:,1]>-1500)&(x>=0)&(x<W)&(y>=0)&(y<H);xx=np.clip(x,0,W-1);yy=np.clip(y,0,H-1)
 sel=ok&ice[yy,xx];r['actual_prior_visibility'].append(dict(view=j+1,valid_scene_rays=int(ok.sum()),Pcliff_rays=int((ok&P[yy,xx]).sum()),corroborated_rays=int((ok&cor[yy,xx]).sum()),qualified_steep_rays=int(sel.sum()),close_lt100m_rays=int((sel&(D0<100)).sum()),mid_lt1000m_rays=int((sel&(D0<1000)).sum())))
# Archive source-supported raster qualification and diagnostic source map.
out=np.stack([P,S,ice],-1).astype(np.uint8)*255;Image.fromarray(out).save(d/'cp057-ice-class-audit-mask.png')
r['atlas_sha256']=hashlib.sha256((d/'cp057-ice-class-audit-mask.png').read_bytes()).hexdigest()
(d/'cp057-ice-class-audit.json').write_text(json.dumps(r,indent=2));print(json.dumps(r,indent=2))
