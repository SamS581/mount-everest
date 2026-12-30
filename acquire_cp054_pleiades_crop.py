#!/usr/bin/env /usr/bin/python3
"""Bounded uncompressed native row retrieval, no source imagery."""
from pathlib import Path
from urllib.request import Request,urlopen
from osgeo import gdal,osr
import numpy as np,hashlib,json,math
p=Path(__file__).parent;d=p/'data';q=json.load(open(d/'cp034-pleiades-header.json'));t=q['tags'];T=lambda k:t[str(k)]['value'];u=q['source_url'];N=q['source_bytes']
assert T(259)==[1] and T(258)==[32] and T(339)==[3] and T(278)==[1] and T(33550)==[4.,4.,0.]
W,H=T(256)[0],T(257)[0];startxyz=T(33922)[3:];offset=np.asarray(T(273),np.int64);count=np.asarray(T(279),np.int64)
assert np.all(count==W*4) and np.all(np.diff(offset)==W*4)
# Bounded view-facing source area in optional virtual visual study; chosen
# before evaluating elevations, not real-world access/navigation guidance.
bounds=(483800.,3094100.,486800.,3096900.) # approved local scene+registration strip; only original scene geometry
x0=max(0,math.floor((bounds[0]-startxyz[0])/4));x1=min(W,math.ceil((bounds[2]-startxyz[0])/4))
y0=max(0,math.floor((startxyz[1]-bounds[3])/4));y1=min(H,math.ceil((startxyz[1]-bounds[1])/4))
assert 0<x1-x0<760 and 0<y1-y0<705
total=(y1-y0)*W*4;assert total<14_400_000
ranges=[];rows=[]
for y in range(y0,y1,160):
 ye=min(y1,y+160);a=int(offset[y]);b=int(offset[ye-1]+count[ye-1]-1)
 with urlopen(Request(u,headers={'Range':f'bytes={a}-{b}'}),timeout=90) as r:
  assert r.status==206 and r.headers.get('Content-Range')==f'bytes {a}-{b}/{N}'
  z=r.read(b-a+1)
 assert len(z)==(ye-y)*W*4
 ranges.append({'start':a,'end':b,'bytes':len(z),'sha256':hashlib.sha256(z).hexdigest()})
 Z=np.frombuffer(z,'<f4').reshape(ye-y,W)[:,x0:x1].copy();rows.append(Z);print('rows read',y,ye,flush=True)
Z=np.concatenate(rows,axis=0);out=d/'cp054-pleiades-2017-control-crop.tif';gdal.UseExceptions();gt=(startxyz[0]+x0*4,4.,0.,startxyz[1]-y0*4,0.,-4.)
a=gdal.GetDriverByName('GTiff').Create(str(out),x1-x0,y1-y0,1,gdal.GDT_Float32,options=['TILED=YES','COMPRESS=DEFLATE']);a.SetGeoTransform(gt);crs=osr.SpatialReference();crs.ImportFromEPSG(32645);a.SetProjection(crs.ExportToWkt());a.GetRasterBand(1).SetNoDataValue(-9999.);a.GetRasterBand(1).WriteArray(Z);a=None
valid=np.isfinite(Z)&(Z>4000)&(Z<9000)
rec={'native_source_window':[x0,y0,x1-x0,y1-y0],'native_native_spacing_m':4,'native_geotransform':gt,'total_source_bytes':total,'source_range_records':ranges,'publisher_file_bytes':N,'publisher_full_md5':q['publisher_md5'],'entire_file_not_downloaded_so_full_MD5_not_verified':True,'crop_sha256':hashlib.sha256(out.read_bytes()).hexdigest(),'crop_bytes':out.stat().st_size,'valid_samples':int(valid.sum()),'total_samples':int(valid.size),'source':'Etienne Berthier, DOI https://doi.org/10.5281/zenodo.6979691, CC BY4.0','date':'2017-03-23','vertical_reference':'Horizontal WGS84 UTM45N GeoTIFF; article reports elevations relative to geoid but precise geoid unspecified; no assumed conversion. Empirical local registration only if independent stable proxy permits.'}
(d/'cp054-pleiades-crop-acquisition.json').write_text(json.dumps(rec,indent=2)+'\n');print(json.dumps(rec,indent=2))
