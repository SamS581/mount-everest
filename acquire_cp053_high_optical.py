#!/usr/bin/env /usr/bin/python3
"""Bounded open Sentinel L2A native-scale high-model scenic material audit.
Separate dates: October/November 2024, underlying 2002-2016 stereo DEM;
no current conditions or material survey. Same known CP017 public items."""
import json,hashlib,sys
from pathlib import Path
from osgeo import gdal
import numpy as np
gdal.UseExceptions();gdal.SetConfigOption('GDAL_DISABLE_READDIR_ON_OPEN','EMPTY_DIR');gdal.SetConfigOption('CPL_VSIL_CURL_ALLOWED_EXTENSIONS','.tif');gdal.SetConfigOption('GDAL_HTTP_MAX_RETRY','2')
p=Path(__file__).parent;d=p/'data';out=d/'cp053-optical';out.mkdir(exist_ok=True)
prior=json.loads((d/'cp017-native-acquisition.json').read_text())
grid=json.loads((d/'satellite-acquisition.json').read_text())['grid'];xmin,ymin,xmax,ymax=grid['bounds'];step=(xmax-xmin)/1024
# Region predeclared from actual CP051 3 cardinal depth-hit coverage;
# centered exactly on existing world zero, ±~5.4km scene scale, native 10m-equivalent.
C=R=511.;window=160.;size=1080
bounds=(xmin+(C+.5-window)*step,ymax-(R+.5+window)*step,xmin+(C+.5+window)*step,ymax-(R+.5-window)*step)
path=d/'cp053-high-optical-acquisition.json'
report=json.loads(path.read_text()) if path.exists() else dict(scope='Dated optional scenic material source audit, 2024 optics vs separately dated stereo terrain; no true albedo, current coverage or actual access',credit=prior['credit'],license=prior['license'],crs='EPSG:3857',bounds=bounds,size=size,dem_pixel_center=[C,R],dem_window=window,dates={})
bands=['scl'] if '--scl' in sys.argv else ['green','nir']
for date in ['2024-10-28','2024-11-07','2024-11-17']:
 meta=prior['dates'][date];m=report['dates'].setdefault(date,{'items':meta['items'],'bands':{}})
 for band in bands:
  assets=meta['bands'][band]['assets'];f=out/f'{date}-{band}.tif'
  if not f.exists():
   ds=gdal.Warp(str(f),['/vsicurl/'+q['href'] for q in assets],format='GTiff',dstSRS='EPSG:3857',outputBounds=bounds,width=size,height=size,resampleAlg='near' if band=='scl' else 'bilinear',overviewLevel='NONE',warpMemoryLimit=32,multithread=False,creationOptions=['COMPRESS=DEFLATE']);assert ds;ds=None
  dset=gdal.Open(str(f));a=dset.ReadAsArray();assert a.shape[-2:]==(size,size)
  m['bands'][band]=dict(sha256=hashlib.sha256(f.read_bytes()).hexdigest(),bytes=f.stat().st_size,geotransform=dset.GetGeoTransform(),assets=assets,native_posting_ground_m=20 if band=='scl' else 10,valid_positive_fraction=float((a>0).mean()))
  if band=='scl':m['bands'][band]['class_counts']={str(k):int(v) for k,v in zip(*np.unique(a,return_counts=True))}
  path.write_text(json.dumps(report,indent=2));print(date,band,m['bands'][band]['bytes'],m['bands'][band].get('class_counts'),flush=True)
