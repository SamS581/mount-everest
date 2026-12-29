#!/usr/bin/env python3
"""Bounded public GEM-15 DSM native range crop. Never download full 1GB tile."""
import json,hashlib,math
from pathlib import Path
from osgeo import gdal
import numpy as np
gdal.UseExceptions();gdal.SetConfigOption('GDAL_DISABLE_READDIR_ON_OPEN','EMPTY_DIR');gdal.SetConfigOption('CPL_VSIL_CURL_ALLOWED_EXTENSIONS','.tif');gdal.SetConfigOption('GDAL_HTTP_MAX_RETRY','1');gdal.SetConfigOption('GDAL_HTTP_TIMEOUT','35');gdal.SetConfigOption('CPL_VSIL_CURL_CHUNK_SIZE','65536')
root=Path(__file__).parent;d=root/'data';cache=d/'gem-cache';cache.mkdir(exist_ok=True)
bounds=[489600,3091900,494200,3096000] # bounded study, only Nepal-side valid pixels
out={'license':'CC BY 4.0','credit':'This dataset is produced by Google','doi':'https://doi.org/10.31223/X55N75','version':'GEM-15 v1.1.0','official_catalog':'https://developers.google.com/earth-engine/datasets/catalog/projects_climate-and-sustainability_assets_gem-15_v1_1','native_horizontal_m':15,'vertical_datum':'EGM2008 EPSG:3855 orthometric','requested_native_crop_utm45n':bounds,'items':[]}
for path in ('cp018-gem-item.json','cp018-gem-item-north.json'):
 q=json.load(open(root/path));a=q['assets']['dsm'];t=gdal.Open('/vsicurl/'+a['href']);assert t and t.RasterCount==5;gt=t.GetGeoTransform();assert abs(gt[1]-15)<1e-6 and abs(gt[5]+15)<1e-6
 x0=max(0,int(math.floor((bounds[0]-gt[0])/15)));x1=min(t.RasterXSize,int(math.ceil((bounds[2]-gt[0])/15)));y0=max(0,int(math.floor((gt[3]-bounds[3])/15)));y1=min(t.RasterYSize,int(math.ceil((gt[3]-bounds[1])/15)))
 w,h=x1-x0,y1-y0;assert 0<w<500 and 0<h<500,'bounded crop only'
 p=cache/(q['id']+'-cp023-dsm.tif');print('range crop',q['id'],x0,y0,w,h,flush=True)
 ds=gdal.Translate(str(p),t,srcWin=[x0,y0,w,h],format='GTiff',creationOptions=['COMPRESS=DEFLATE','TILED=YES']);assert ds;ds=None
 z=gdal.Open(str(p));arr=z.ReadAsArray();valid=np.isfinite(arr[0]);print('valid',valid.sum(),'of',valid.size,flush=True)
 out['items'].append({'item':q['id'],'source_href':a['href'],'source_metadata':a,'native_src_window':[x0,y0,w,h],'local_path':str(p.relative_to(root)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size,'valid_DSM_pixels':int(valid.sum()),'native_geotransform':z.GetGeoTransform()})
 (d/'cp023-gem-acquisition.json').write_text(json.dumps(out,indent=2)+'\n')
