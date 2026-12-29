#!/usr/bin/env python3
"""Bounded regional public source SCL and RGI subset for conservative dated
bedrock interpretation only, never current conditions or route."""
import json,hashlib,urllib.request,urllib.parse
from pathlib import Path
from osgeo import gdal
root=Path(__file__).parent;d=root/'data';cache=d/'satellite-cache';gdal.UseExceptions()
gdal.SetConfigOption('GDAL_DISABLE_READDIR_ON_OPEN','EMPTY_DIR');gdal.SetConfigOption('CPL_VSIL_CURL_ALLOWED_EXTENSIONS','.tif');gdal.SetConfigOption('GDAL_HTTP_MAX_RETRY','1');gdal.SetConfigOption('GDAL_HTTP_TIMEOUT','30')
base=json.loads((d/'satellite-acquisition.json').read_text())['grid']['bounds'];s=(base[2]-base[0])/1024
C0,C1,R0,R1=424,564,528,652;sub=2
bounds=(base[0]+(C0+.5)*s,base[3]-(R1+.5)*s,base[0]+(C1+.5)*s,base[3]-(R0+.5)*s);w=(C1-C0)*sub;h=(R1-R0)*sub
rec={'credit':'Contains modified Copernicus Sentinel data 2024','source':'Element 84 Earth Search Sentinel-2 L2A, native SCL 20m','license':'https://dataspace.copernicus.eu/terms-and-conditions','grid_bounds':bounds,'grid_shape':[w,h],'dem_grid_bounds':[C0,R0,C1,R1],'dates':{}}
source=json.loads((d/'cp017-native-acquisition.json').read_text())
for date in ['2024-10-28','2024-11-07','2024-11-17']:
 rec['dates'][date]={}
 for band in ['scl','visual']:
  p=cache/f'cp023-{date}-{band}.tif';assets=source['dates'][date]['bands'][band]['assets']
  if not p.exists():
   ds=gdal.Warp(str(p),['/vsicurl/'+a['href'] for a in assets],format='GTiff',dstSRS='EPSG:3857',outputBounds=bounds,width=w,height=h,resampleAlg='near' if band=='scl' else 'bilinear',overviewLevel='NONE',warpMemoryLimit=16,multithread=False,creationOptions=['COMPRESS=DEFLATE']);assert ds;ds=None
  ds=gdal.Open(str(p));assert (ds.RasterXSize,ds.RasterYSize)==(w,h)
  rec['dates'][date][band]={'path':str(p.relative_to(root)),'source_assets':assets,'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'size':p.stat().st_size}
  (d/'cp023-rock-context-acquisition.json').write_text(json.dumps(rec,indent=2)+'\n');print(date,band,p.stat().st_size,flush=True)
url='https://www.glims.org/geoserver/ows?'+urllib.parse.urlencode({'service':'WFS','version':'1.1.0','request':'GetFeature','typeName':'GLIMS:RGI2000-v7.0-G-15_south_asia_east_epsg3857','srsName':'EPSG:3857','bbox':','.join(map(str,bounds))+',EPSG:3857','outputFormat':'application/json','maxFeatures':'100'})
p=d/'cp023-rgi7-historic.geojson'
if not p.exists():
 with urllib.request.urlopen(url,timeout=45) as r: raw=r.read(3_000_000);j=json.loads(raw)
 assert j['type']=='FeatureCollection' and len(j['features'])>0 and len(j['features'])<100
 p.write_bytes(raw)
j=json.loads(p.read_text());rec['rgi']={'source':'RGI Consortium (2023), Randolph Glacier Inventory version 7.0','doi':'https://doi.org/10.5067/F6JMOVY5NAVZ','license':'CC BY 4.0','url':url,'path':str(p.relative_to(root)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'features':len(j['features']),'limits':'Historical glacier inventory exclusion, not actual current ice extent.'}
(d/'cp023-rock-context-acquisition.json').write_text(json.dumps(rec,indent=2)+'\n');print('RGI',len(j['features']),flush=True)
