#!/usr/bin/env python3
"""Historical, source-backed glacier/debris region for scenic visualization.
RGI7 CC BY 4.0 + GFZ historical debris estimates CC BY 3.0. No operational route.
"""
import json,hashlib,base64,math
from pathlib import Path
from osgeo import ogr,gdal,osr
import numpy as np
from scipy.ndimage import gaussian_filter,map_coordinates
from PIL import Image,ImageDraw
R=Path(__file__).parent;d=R/'data';cache=d/'glacier-cache';gdal.UseExceptions();ogr.UseExceptions()
meta=json.load(open(d/'west-vista-spectral-acquisition.json'));B=meta['bounds'];N=512;x0,y0,x1,y1=B
s3857=osr.SpatialReference();s3857.ImportFromEPSG(3857);s3857.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
s4326=osr.SpatialReference();s4326.ImportFromEPSG(4326);s4326.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
T=osr.CoordinateTransformation(s4326,s3857);IT=osr.CoordinateTransformation(s3857,s4326)
def raster(layer):
 mem=gdal.GetDriverByName('MEM').Create('',N,N,1,gdal.GDT_Byte);mem.SetGeoTransform([x0,(x1-x0)/N,0,y1,0,-(y1-y0)/N]);mem.SetProjection(s3857.ExportToWkt())
 gdal.RasterizeLayer(mem,[1],layer,burn_values=[1]);return mem.ReadAsArray().astype(bool)
rgi=ogr.Open(str(d/'rgi7-wfs-response.json'));rg=rgi.GetLayer(0);M=raster(rg)
assert 100000<M.sum()<200000
# Source GFZ debris shapes are in geographic degrees per source docs.
src=ogr.Open(str(next(cache.glob('15*.shp'))));ly=src.GetLayer(0);lon0,lat0,_=IT.TransformPoint(x0,y0);lon1,lat1,_=IT.TransformPoint(x1,y1);ly.SetSpatialFilterRect(lon0,lat0,lon1,lat1)
ring=ogr.Geometry(ogr.wkbLinearRing);[ring.AddPoint_2D(x,y) for x,y in [(x0,y0),(x1,y0),(x1,y1),(x0,y1),(x0,y0)]];bbox=ogr.Geometry(ogr.wkbPolygon);bbox.AddGeometry(ring)
sub=ogr.GetDriverByName('Memory').CreateDataSource('subset');layer=sub.CreateLayer('debris',s3857,ogr.wkbUnknown);records=[]
for f in ly:
 g=f.GetGeometryRef()
 if g is None:continue
 g=g.Clone();g.Transform(T)
 if not g.IsValid():g=g.MakeValid()
 g=g.Intersection(bbox)
 if g.IsEmpty() or g.GetArea()<=0:continue
 ft=ogr.Feature(layer.GetLayerDefn());ft.SetGeometry(g);layer.CreateFeature(ft)
 rec={k:f[k] for k in ('RGIId','GLIMSId','DC_Area','DC_BgnDate','DC_EndDate','DC_CTSmean')};records.append({'type':'Feature','properties':rec,'geometry':json.loads(g.ExportToJson())})
assert records
D=raster(layer);DC=D&M
rgi_copy={'type':'FeatureCollection','crs':{'type':'name','properties':{'name':'EPSG:3857'}},'features':json.load(open(d/'rgi7-wfs-response.json'))['features']}
(d/'rgi7-west-historical.geojson').write_text(json.dumps(rgi_copy,separators=(',',':'))+'\n')
(d/'gfz-debris-west-historical.geojson').write_text(json.dumps({'type':'FeatureCollection','crs':{'type':'name','properties':{'name':'EPSG:3857'}},'features':records},separators=(',',':'))+'\n')
scl={}
for date in ['2024-10-28','2024-11-07','2024-11-17']:
 p=d/'satellite-cache'/f'west-vista-{date}-scl.tif';scl[date]=gdal.Open(str(p)).ReadAsArray()
# Independent date corroboration, not training GFZ mask to current state.
a,b,h=[scl[k] for k in scl];known=np.isin(a,[5,11])+np.isin(b,[5,11]);known=np.isin(a,[5,11]).astype(float)+np.isin(b,[5,11]).astype(float)
prob=((a==5).astype(float)+(b==5).astype(float))/np.maximum(known,1)
# A historically mapped debris-covered region is an explicit appearance prior
# for this scenic portrayal; recent snow conflicting with it remains visible.
# No new claimed mapping of contemporary debris thickness, lake or crevasse.
rgiSoft=gaussian_filter(M.astype(float),.72);debrisSoft=gaussian_filter(DC.astype(float),.78)
season=gaussian_filter((prob*known).astype(float),.7)/np.maximum(gaussian_filter(known,.7),1e-6)
out=np.round(np.stack([rgiSoft,debrisSoft,season],axis=-1)*255).astype(np.uint8)
def pack(a):raw=np.ascontiguousarray(a).tobytes();return {'width':a.shape[1],'height':a.shape[0],'sha256':hashlib.sha256(raw).hexdigest(),'b64':base64.b64encode(raw).decode()}
material=pack(out);(d/'glacier-context-material.json').write_text(json.dumps(material,separators=(',',':'))+'\n')
# Actual source bands and glacier/debris overlays for independent review.
visual=np.array(Image.open(R/'proof/west-vista-2024-11-17-visual.png').convert('RGB'));o=visual.copy()
o[M]=(visual[M].astype(float)*.62+np.array([80,210,235])*.38).astype(np.uint8)
o[DC]=(visual[DC].astype(float)*.53+np.array([180,91,36])*.47).astype(np.uint8)
p=Image.new('RGB',(N*2,N+54),(16,20,27));p.paste(Image.fromarray(visual),(0,24));p.paste(Image.fromarray(o),(N,24));draw=ImageDraw.Draw(p);draw.text((8,5),'Actual historical Sentinel-2 observation, Nov 17 2024',fill='white');draw.text((N+8,5),'RGI7 historic glacier (cyan), GFZ historic debris (brown)',fill='white')
draw.text((8,N+29),'RGI Consortium (2023) CC BY 4.0; Scherler, Wulf & Gorelick (2018), GFZ CC BY 3.0. Contains modified Copernicus Sentinel data 2024.',fill='white')
p.save(R/'proof/CP011-historical-glacier-debris-evidence.jpg',quality=92)
stats={}
for dt,s in scl.items():
 valid=M&np.isin(s,[5,11])
 stats[dt]={'valid_inside_historical_glacier':int(valid.sum()),'bare_scl_inside':int((valid&(s==5)).sum()),'historical_debris_valid':int((valid&DC).sum()),'bare_inside_historical_debris':int((valid&DC&(s==5)).sum())}
q={'rgi_source':'RGI Consortium (2023), Randolph Glacier Inventory version 7.0. https://doi.org/10.5067/F6JMOVY5NAVZ','rgi_license':'CC BY 4.0 https://creativecommons.org/licenses/by/4.0/','rgi_request':(d/'rgi-request-url.txt').read_text().strip(),'rgi_wfs_sha256':hashlib.sha256((d/'rgi7-wfs-response.json').read_bytes()).hexdigest(),'rgi_features':rg.GetFeatureCount(),'gfz_source':'Scherler, Dirk; Wulf, Hendrik; Gorelick, Noel (2018): Supraglacial Debris Cover. GFZ Data Services. https://doi.org/10.5880/GFZ.3.3.2018.005','gfz_license':'CC BY 3.0 https://creativecommons.org/licenses/by/3.0/','gfz_acquisition':json.load(open(cache/'gfz-acquisition.json')),'clipped_debris_features':len(records),'raster_grid_crs':'EPSG:3857','raster_bounds':B,'grid_native_source_note':'RGI7 outlines historical dates; GFZ Landsat NDSI 30m source derived historical debris estimate (2013–17); 512×512 17.9 projected m/texel is rasterization/oversampling, not new source resolution.','historical_glacier_pixels':int(M.sum()),'historical_debris_pixels_raw':int(D.sum()),'historical_debris_pixels_intersect_rgi7':int(DC.sum()),'historical_debris_overlap_fraction':float(DC.sum()/D.sum()),'sentinel_date_audit':stats,'packed_sha256':material['sha256'],'limits':'Historic different-date outlines and debris estimates, not current mapping. Sentinel SCL audit independent date conditions; bare class not geological truth. Scene uses historical debris appearance as prior and recent seasonal observations as visual context. No inferred real hazards, actual travel or climb instructions.'}
(d/'glacier-context-report.json').write_text(json.dumps(q,indent=2)+'\n');print(json.dumps(q,indent=2))
