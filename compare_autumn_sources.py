#!/usr/bin/env python3
"""Inspect source date seasonal appearance, not predictive current conditions."""
import json,hashlib
from pathlib import Path
from urllib.request import urlopen
from osgeo import gdal
from PIL import Image
import numpy as np
root=Path(__file__).parent;d=root/'data';cache=d/'satellite-cache'
report=json.loads((d/'west-vista-spectral-acquisition.json').read_text());bounds=report['bounds'];size=report['size'];gdal.UseExceptions();gdal.SetConfigOption('GDAL_DISABLE_READDIR_ON_OPEN','EMPTY_DIR');gdal.SetConfigOption('CPL_VSIL_CURL_ALLOWED_EXTENSIONS','.tif')
out={}
for date in ['2024-10-08','2024-10-28']:
 u=f'https://earth-search.aws.element84.com/v1/search?collections=sentinel-2-l2a&bbox=86.7,27.85,87.15,28.2&datetime={date}T00:00:00Z/{date}T23:59:59Z&limit=25'
 f=[q for q in json.load(urlopen(u,timeout=20))['features'] if q['id'].startswith('S2A_') and q['id'].split('_')[1] in ['45RVL','45RWL','45RVM','45RWM']]
 assert len(f)==4,[q['id'] for q in f]
 rec=out[date]={'stac':u,'items':[dict(id=q['id'],properties=q['properties'],assets={k:{'href':q['assets'][k]['href'],'raster:bands':q['assets'][k].get('raster:bands')} for k in ['red','green','blue','visual','scl']}) for q in f],'bands':{}}
 for band in ['scl','visual']:
  p=cache/f'west-vista-{date}-{band}.tif'
  if not p.exists():
   ds=gdal.Warp(str(p),['/vsicurl/'+q['assets'][band]['href'] for q in f],format='GTiff',dstSRS='EPSG:3857',outputBounds=bounds,width=size,height=size,resampleAlg='near' if band=='scl' else 'bilinear',overviewLevel='AUTO',warpMemoryLimit=32,multithread=False,creationOptions=['COMPRESS=DEFLATE']);ds=None
  ds=gdal.Open(str(p));a=ds.ReadAsArray()
  rec['bands'][band]={'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size,'geotransform':ds.GetGeoTransform(),'assets':[q['assets'][band] for q in f]}
  if band=='scl':
   unique,count=np.unique(a,return_counts=True);rec['class_counts']={int(k):int(v) for k,v in zip(unique,count)}
  else:Image.fromarray(np.moveaxis(a,0,-1).astype(np.uint8)).save(root/'proof'/f'west-vista-{date}-visual.png')
  print(date,band,p.stat().st_size,flush=True)
(d/'west-autumn-source-audit.json').write_text(json.dumps(out,indent=2)+'\n')
for dt,v in out.items():print(dt,v['class_counts'])
