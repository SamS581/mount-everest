#!/usr/bin/env python3
"""Restore already-acquired verified optical windows; season mask-first only."""
import json,hashlib,urllib.request,sys
from pathlib import Path
import numpy as np
from osgeo import gdal
gdal.UseExceptions();gdal.SetConfigOption('GDAL_DISABLE_READDIR_ON_OPEN','EMPTY_DIR');gdal.SetConfigOption('CPL_VSIL_CURL_ALLOWED_EXTENSIONS','.tif');gdal.SetConfigOption('GDAL_HTTP_MAX_RETRY','1');gdal.SetConfigOption('GDAL_HTTP_TIMEOUT','35')
r=Path(__file__).parent;d=r/'data';cache=d/'satellite-cache';cache.mkdir(exist_ok=True)
old=json.loads((d/'cp017-native-acquisition.json').read_text());prev=json.loads((d/'satellite-acquisition.json').read_text());prev['dates'].update(json.loads((d/'west-autumn-source-audit.json').read_text()))
recpath=d/'cp027-bounded-acquisition.json'
rec=json.loads(recpath.read_text()) if recpath.exists() else {'credit':'Contains modified Copernicus Sentinel data 2024','license':old['license'],'bounds':old['bounds'],'size':old['size'],'dates':{}}
def acquire(date,band,assets,out,expected=None):
 if not out.exists():
  ds=gdal.Warp(str(out),['/vsicurl/'+a['href'] for a in assets],format='GTiff',dstSRS='EPSG:3857',outputBounds=old['bounds'],width=old['size'],height=old['size'],resampleAlg='near' if band=='scl' else 'bilinear',overviewLevel='NONE',warpMemoryLimit=16,multithread=False,creationOptions=['COMPRESS=DEFLATE']);assert ds;ds=None
 sha=hashlib.sha256(out.read_bytes()).hexdigest()
 if expected: assert sha==expected,(out,sha,expected)
 return {'path':str(out.relative_to(r)),'assets':[{'href':x['href'],'raster:bands':x.get('raster:bands')} for x in assets],'sha256':sha,'bytes':out.stat().st_size}
for date in ['2024-10-28','2024-11-07','2024-11-17']:
 row=rec['dates'].setdefault(date,{'items':prev['dates'][date]['items'],'bands':{}})
 for band in ['scl','green','nir']:
  q=old['dates'][date]['bands'][band];p=cache/f'cp017-native-{date}-{band}.tif';row['bands'][band]=acquire(date,band,q['assets'],p,q['sha256'])
  recpath.write_text(json.dumps(rec,indent=2)+'\n');print(date,band,row['bands'][band]['bytes'],flush=True)
if '--autumn-only' in sys.argv:exit()
ids={x.split('_')[1] for x in old['dates']['2024-11-07']['items']}
for date in ['2024-02-11','2024-02-16','2024-04-26']:
 if date not in rec['dates']:
  u=f'https://earth-search.aws.element84.com/v1/search?collections=sentinel-2-l2a&bbox=86.7,27.85,87.15,28.2&datetime={date}T00:00:00Z/{date}T23:59:59Z&limit=25'
  fs=json.load(urllib.request.urlopen(u,timeout=30))['features'];fs=[f for f in fs if f['id'].split('_')[1] in ids];assert len(fs)==4
  rec['dates'][date]={'catalog':u,'items':[{'id':f['id'],'properties':{k:f['properties'].get(k) for k in ['datetime','eo:cloud_cover','view:sun_azimuth','view:sun_elevation']},'assets':{b:f['assets'][b] for b in ['scl','green','nir']}} for f in fs],'bands':{}}
  recpath.write_text(json.dumps(rec,indent=2)+'\n')
 row=rec['dates'][date]
 for band in (['scl','green','nir'] if '--optical' in sys.argv else ['scl']):
  row['bands'][band]=acquire(date,band,[f['assets'][band] for f in row['items']],cache/f'cp027-{date}-{band}.tif')
  recpath.write_text(json.dumps(rec,indent=2)+'\n');print(date,band,row['bands'][band]['bytes'],flush=True)
