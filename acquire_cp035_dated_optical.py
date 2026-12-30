#!/usr/bin/env /usr/bin/python3
"""Precisely bounded native spring2017 Sentinel crop, SCL first."""
from pathlib import Path
from osgeo import gdal
import numpy as np,json,hashlib,math,sys
p=Path(__file__).parent;d=p/'data';gdal.UseExceptions()
for k,v in {'GDAL_DISABLE_READDIR_ON_OPEN':'EMPTY_DIR','CPL_VSIL_CURL_ALLOWED_EXTENSIONS':'.tif','GDAL_HTTP_MAX_RETRY':'1','GDAL_HTTP_TIMEOUT':'30'}.items():gdal.SetConfigOption(k,v)
cat=json.load(open(d/'cp035-2017-sentinel-catalog.json'));records={x['properties']['datetime'][:10]:x for x in cat['features']}
dates=['2017-03-09','2017-03-29','2017-04-18'];bounds=(483480.,3097180.,488820.,3099020.)
assert all(k in records for k in dates)
f=d/'cp035-optical-acquisition.json'
meta=json.load(open(f)) if f.exists() else {'source':'Modified Copernicus Sentinel data 2017; Sentinel-2 L2A, Element84 Earth Search public COG','license':'https://dataspace.copernicus.eu/terms-and-conditions','training_dates':dates[:2],'whole_date_holdout':dates[2],'source_native_bounds_utm45n':bounds,'dates':{}}
bands=['scl'] if '--mask' in sys.argv else ['red','green','blue','nir']
for date in dates:
 q=records[date];a=meta['dates'].setdefault(date,{'item':q['id'],'datetime':q['properties']['datetime'],'source_orbit':q['properties'].get('sat:relative_orbit'),'processing_baseline':q['properties'].get('s2:processing_baseline'),'bands':{}})
 for band in bands:
  asset=q['assets'][band];pixel=20 if band=='scl' else 10
  dest=d/f'cp035-2017-{date[5:]}-{band}.tif'
  if not dest.exists():
   ds=gdal.Open('/vsicurl/'+asset['href']);gt=ds.GetGeoTransform()
   assert gt[1]==pixel and gt[5]==-pixel
   x0=round((bounds[0]-gt[0])/pixel);x1=round((bounds[2]-gt[0])/pixel);y0=round((gt[3]-bounds[3])/pixel);y1=round((gt[3]-bounds[1])/pixel)
   assert 0<=x0<x1<=ds.RasterXSize and 0<=y0<y1<=ds.RasterYSize and x1-x0<=600 and y1-y0<=220
   z=gdal.Translate(str(dest),ds,srcWin=[x0,y0,x1-x0,y1-y0],format='GTiff',creationOptions=['TILED=YES','COMPRESS=DEFLATE']);z=None
  z=gdal.Open(str(dest));Z=z.ReadAsArray()
  a['bands'][band]={'href':asset['href'],'raster_bands':asset.get('raster:bands'),'native_geotransform':z.GetGeoTransform(),'shape':list(Z.shape),'bytes':dest.stat().st_size,'sha256':hashlib.sha256(dest.read_bytes()).hexdigest()}
  if band=='scl':
   v,c=np.unique(Z,return_counts=True);a['bands'][band]['counts']={str(int(x)):int(y) for x,y in zip(v,c)}
   a['clear_fraction']=float(np.isin(Z,[4,5,6,11]).mean());print(date,a['clear_fraction'],a['bands'][band]['counts'],flush=True)
  f.write_text(json.dumps(meta,indent=2)+'\n')
  print(date,band,dest.stat().st_size,flush=True)
