#!/usr/bin/env python3
"""Acquire only regional, overview-resolution Copernicus Sentinel-2 crops.
Use GDAL's public HTTPS COG range reads; no full scene downloads.
Training date is frozen; later observation is a reserved comparison only.
"""
from osgeo import gdal
from urllib.request import urlopen
import json, math, hashlib, os
from pathlib import Path
import numpy as np
from PIL import Image
gdal.UseExceptions()
root=Path(__file__).parent
cache=root/'data'/'satellite-cache'; cache.mkdir(parents=True, exist_ok=True)
proof=root/'proof'
half=20037508.342789244; tile=2*half/4096
bounds=(-half+3035*tile,half-1718*tile,-half+3039*tile,half-1714*tile)
dates=['2024-11-07','2024-11-17']; grids=['45RVL','45RWL','45RVM','45RWM']
report={'credit':'Contains modified Copernicus Sentinel data 2024. Source: Sentinel-2 L2A COGs, Element 84 Earth Search.',
'license':'https://dataspace.copernicus.eu/terms-and-conditions','registry':'https://registry.opendata.aws/sentinel-2-l2a-cogs/',
'grid':{'crs':'EPSG:3857','bounds':bounds,'size':512},'dates':{}}
gdal.SetConfigOption('GDAL_DISABLE_READDIR_ON_OPEN','EMPTY_DIR')
gdal.SetConfigOption('CPL_VSIL_CURL_ALLOWED_EXTENSIONS','.tif')
gdal.SetConfigOption('GDAL_HTTP_MAX_RETRY','2')
gdal.SetConfigOption('GDAL_HTTP_TIMEOUT','60')
for date in dates:
 url=f'https://earth-search.aws.element84.com/v1/search?collections=sentinel-2-l2a&bbox=86.7,27.85,87.15,28.2&datetime={date}T00:00:00Z/{date}T23:59:59Z&limit=25'
 features=json.load(urlopen(url,timeout=30))['features']
 selected=[f for f in features if f['id'].startswith('S2A_') and f['id'].split('_')[1] in grids]
 assert len(selected)==4, [f['id'] for f in selected]
 selected.sort(key=lambda f:f['id'])
 rec=report['dates'][date]={'stac':url,'items':[{'id':f['id'],'properties':f['properties'],'assets':{k:{'href':f['assets'][k]['href'],'raster:bands':f['assets'][k].get('raster:bands')} for k in ['visual','scl','red','green','blue']}} for f in selected],'crops':{}}
 bands=['visual','scl']+(['red','green','blue'] if date==dates[0] else [])
 for band in bands:
  out=cache/f'{date}-{band}.tif'
  if not out.exists():
   inputs=['/vsicurl/'+f['assets'][band]['href'] for f in selected]
   ds=gdal.Warp(str(out),inputs,format='GTiff',dstSRS='EPSG:3857',outputBounds=bounds,width=512,height=512,
      resampleAlg='near' if band=='scl' else 'bilinear',overviewLevel='AUTO',warpMemoryLimit=32,
      multithread=False,creationOptions=['COMPRESS=DEFLATE'])
   assert ds; ds=None
  ds=gdal.Open(str(out)); a=ds.ReadAsArray(); assert a.shape[-2:]==(512,512)
  assert np.count_nonzero(a)>2500
  rec['crops'][band]={'sha256':hashlib.sha256(out.read_bytes()).hexdigest(),'bytes':out.stat().st_size,'shape':a.shape,'geotransform':ds.GetGeoTransform()}
  if band=='visual':Image.fromarray(np.moveaxis(a,0,-1).astype(np.uint8)).save(proof/f'sentinel-{date}-tci.png')
  if band=='scl':
   palette=np.array([[0,0,0],[255,0,0],[47,43,55],[77,57,43],[60,104,42],[151,120,84],[40,89,150],[130,130,130],[188,188,188],[232,232,232],[135,207,219],[235,249,255]],np.uint8)
   Image.fromarray(palette[np.clip(a,0,11)]).save(proof/f'sentinel-{date}-scl.png')
  (root/'data'/'satellite-acquisition.json').write_text(json.dumps(report,indent=2)+'\n')
  print(date,band,rec['crops'][band]['bytes'],flush=True)
