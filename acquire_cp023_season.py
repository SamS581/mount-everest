#!/usr/bin/env python3
"""Independent earlier-season context: selection fixed by catalog cloud
metadata, not by local bare mask or hidden image comparison."""
from pathlib import Path
import json,urllib.request,hashlib
from osgeo import gdal
gdal.UseExceptions();gdal.SetConfigOption('GDAL_DISABLE_READDIR_ON_OPEN','EMPTY_DIR');gdal.SetConfigOption('CPL_VSIL_CURL_ALLOWED_EXTENSIONS','.tif');gdal.SetConfigOption('GDAL_HTTP_MAX_RETRY','1');gdal.SetConfigOption('GDAL_HTTP_TIMEOUT','30')
p=Path(__file__).parent;d=p/'data';cache=d/'satellite-cache';prior=json.loads((d/'cp023-rock-context-acquisition.json').read_text());bounds=prior['grid_bounds'];w,h=prior['grid_shape']
rec={'credit':'Contains modified Copernicus Sentinel data 2024','license':prior['license'],'grid_bounds':bounds,'grid_shape':[w,h],'dates_training':['2024-09-18','2024-10-13'],'whole_date_reserved':'2024-10-08','selection_rule':'Two lowest mean catalog cloud cover dates across the two tiles intersecting narrow study region during Sep1-Oct15 2024; Oct8 next-lowest mean cloud cover reserved whole. No local SCL or terrain fitting used in date selection. Earlier Oct28/Nov7 masks inadequate.','catalog_search':'https://earth-search.aws.element84.com/v1/search?collections=sentinel-2-l2a&bbox=86.86,27.94,86.97,28.04&datetime=2024-09-01T00:00:00Z/2024-10-15T23:59:59Z&limit=100','dates':{}}
for date in rec['dates_training']+[rec['whole_date_reserved']]:
 url=f'https://earth-search.aws.element84.com/v1/search?collections=sentinel-2-l2a&bbox=86.7,27.85,87.15,28.2&datetime={date}T00:00:00Z/{date}T23:59:59Z&limit=25'
 j=json.load(urllib.request.urlopen(url,timeout=30));features=j['features'];assert features
 rec['dates'][date]={'catalog':url,'items':[{'id':f['id'],'cloud_cover':f['properties'].get('eo:cloud_cover')} for f in features]}
 for band in ['scl','visual']:
  out=cache/f'cp023-{date}-{band}.tif';assets=[f['assets'][band] for f in features]
  if not out.exists():ds=gdal.Warp(str(out),['/vsicurl/'+a['href'] for a in assets],format='GTiff',dstSRS='EPSG:3857',outputBounds=bounds,width=w,height=h,resampleAlg='near' if band=='scl' else 'bilinear',overviewLevel='NONE',warpMemoryLimit=16,multithread=False,creationOptions=['COMPRESS=DEFLATE']);assert ds;ds=None
  rec['dates'][date][band]={'path':str(out.relative_to(p)),'source_assets':[{'href':a['href'],'raster:bands':a.get('raster:bands')} for a in assets],'sha256':hashlib.sha256(out.read_bytes()).hexdigest(),'bytes':out.stat().st_size}
  (d/'cp023-season-acquisition.json').write_text(json.dumps(rec,indent=2)+'\n');print(date,band,out.stat().st_size,flush=True)
