#!/usr/bin/env python3
"""Bounded spring optical context near source photograph geotag; no tent
positions, present weather, route or operational field guidance inferred."""
from pathlib import Path
from urllib.request import urlopen
import json,hashlib
from osgeo import gdal
gdal.UseExceptions();gdal.SetConfigOption('GDAL_DISABLE_READDIR_ON_OPEN','EMPTY_DIR');gdal.SetConfigOption('CPL_VSIL_CURL_ALLOWED_EXTENSIONS','.tif');gdal.SetConfigOption('GDAL_HTTP_MAX_RETRY','1');gdal.SetConfigOption('GDAL_HTTP_TIMEOUT','30')
p=Path(__file__).parent;d=p/'data';cache=d/'satellite-cache';b=json.loads((d/'satellite-acquisition.json').read_text())['grid']['bounds'];s=(b[2]-b[0])/1024
C0,C1,R0,R1=310,322,467,478;bounds=(b[0]+(C0+.5)*s,b[3]-(R1+.5)*s,b[0]+(C1+.5)*s,b[3]-(R0+.5)*s);w,h=40,37
rec={'source':'Element 84 Earth Search Sentinel-2 L2A','credit':'Contains modified Copernicus Sentinel data 2024 and 2025','license':'https://dataspace.copernicus.eu/terms-and-conditions','grid_bounds':bounds,'grid_shape':[w,h],'grid_scene_bounds':[C0,R0,C1,R1],'date_selection':'Apr26 and May1 2024 nearest catalog lower-cloud dates surrounding 29 Apr 2024 source photograph; independent Apr21 2025 low-cloud date near separate 16 Apr 2025 photograph. No imagery inspected before date selection.','dates':{}}
for date in ['2024-04-26','2024-05-01','2025-04-21']:
 url=f'https://earth-search.aws.element84.com/v1/search?collections=sentinel-2-l2a&bbox=86.7,27.85,87.15,28.2&datetime={date}T00:00:00Z/{date}T23:59:59Z&limit=25';j=json.load(urlopen(url,timeout=30));fs=j['features'];assert fs
 rec['dates'][date]={'catalog':url,'items':[{'id':f['id'],'catalog_cloud_cover':f['properties'].get('eo:cloud_cover')} for f in fs]}
 for band in ['scl','visual']:
  q=cache/f'cp025-{date}-{band}.tif';assets=[f['assets'][band] for f in fs]
  if not q.exists():ds=gdal.Warp(str(q),['/vsicurl/'+a['href'] for a in assets],format='GTiff',dstSRS='EPSG:3857',outputBounds=bounds,width=w,height=h,resampleAlg='near' if band=='scl' else 'bilinear',overviewLevel='NONE',warpMemoryLimit=16,multithread=False,creationOptions=['COMPRESS=DEFLATE']);assert ds;ds=None
  rec['dates'][date][band]={'path':str(q.relative_to(p)),'source_assets':[{'href':a['href'],'raster:bands':a.get('raster:bands')} for a in assets],'sha256':hashlib.sha256(q.read_bytes()).hexdigest(),'bytes':q.stat().st_size}
  (d/'cp025-spring-acquisition.json').write_text(json.dumps(rec,indent=2)+'\n');print(date,band,q.stat().st_size,flush=True)
