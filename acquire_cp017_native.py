#!/usr/bin/env python3
"""Source-informed visual material patch only; no navigation model or route."""
import json,math,hashlib,sys
from pathlib import Path
import numpy as np
from PIL import Image
from osgeo import gdal
from urllib.request import urlopen
gdal.UseExceptions();gdal.SetConfigOption('GDAL_DISABLE_READDIR_ON_OPEN','EMPTY_DIR');gdal.SetConfigOption('CPL_VSIL_CURL_ALLOWED_EXTENSIONS','.tif');gdal.SetConfigOption('GDAL_HTTP_MAX_RETRY','2')
root=Path(__file__).parent;d=root/'data';cache=d/'satellite-cache';cache.mkdir(exist_ok=True)
report=json.loads((d/'satellite-acquisition.json').read_text()); xmin,ymin,xmax,ymax=report['grid']['bounds']
step=(xmax-xmin)/1024
# Bounded distant mountain region, 240 source grid cells wide.
# Approximate 10m-equivalent regional source resolution; classification native 20m is sampled on same grid.
R,C=530,340;window=120;bounds=(xmin+(C+.5-window)*step,ymax-(R+.5+window)*step,xmin+(C+.5+window)*step,ymax-(R+.5-window)*step)
size=800
out={'credit':report['credit'],'license':report['license'],'bounds':bounds,'crs':'EPSG:3857','size':size,'dem_pixel_center':[C,R],'dem_window':window,'dates':{}}
bands=['visual','scl','green','nir']
report['dates'].update(json.loads((d/'west-autumn-source-audit.json').read_text()))
for date in ['2024-10-28','2024-11-07','2024-11-17']:
 features=json.load(urlopen(report['dates'][date]['stac'],timeout=30))['features']; ids={f['id'] for f in report['dates'][date]['items']}
 feats=[f for f in features if f['id'] in ids]
 assert len(feats)==4
 meta=out['dates'][date]={'items':sorted(ids),'bands':{}}
 for band in bands:
  p=cache/f'cp017-native-{date}-{band}.tif'
  assets=[f['assets'][band] for f in feats]
  if not p.exists():
   ds=gdal.Warp(str(p),['/vsicurl/'+q['href'] for q in assets],format='GTiff',dstSRS='EPSG:3857',outputBounds=bounds,width=size,height=size,resampleAlg='near' if band=='scl' else 'bilinear',overviewLevel='NONE',warpMemoryLimit=32,multithread=False,creationOptions=['COMPRESS=DEFLATE']);assert ds;ds=None
  ds=gdal.Open(str(p));a=ds.ReadAsArray();assert a.shape[-2:]==(size,size)
  meta['bands'][band]={'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size,'geotransform':ds.GetGeoTransform(),'assets':[{'href':q['href'],'raster:bands':q.get('raster:bands')} for q in assets]}
  if band=='visual':Image.fromarray(np.moveaxis(a,0,-1).astype(np.uint8)).save(root/'proof'/f'cp017-native-{date}-visual.png')
  (d/'cp017-native-acquisition.json').write_text(json.dumps(out,indent=2)+'\n')
  print(date,band,p.stat().st_size,flush=True)
