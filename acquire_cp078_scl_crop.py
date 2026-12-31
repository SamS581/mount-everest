#!/usr/bin/env python3
"""Read only exact official COG range blocks for a tiny prior virtual scene.
No full raster or operational geographic access claim."""
from pathlib import Path
import urllib.request,struct,json,hashlib
from osgeo import gdal
import numpy as np
p=Path('.');d=p/'data';source=json.load(open(d/'cp017-native-acquisition.json'));out=d/'cp078-scl';out.mkdir(exist_ok=True);gdal.UseExceptions()
# Native UTM crop around the previous fictional scene, 20m grid, 260m square.
# Internal source location builds a virtual-only material eligibility mask.
W=(485020.,3097280.,485380.,3097640.)
cap=3_000_000;transferred=0;records=[]
def get(u,lo,hi,total=None):
 global transferred
 n=hi-lo+1;assert transferred+n<=cap
 rq=urllib.request.Request(u,headers={'Range':f'bytes={lo}-{hi}','Accept-Encoding':'identity'})
 with urllib.request.urlopen(rq,timeout=30) as r:
  if r.status!=206:raise RuntimeError('source requires actual partial range; stopped')
  cr=r.headers['Content-Range'];a,b,c=cr.replace('bytes ','').replace('/','-').split('-');assert (int(a),int(b))==(lo,hi) and (total is None or int(c)==total)
  raw=r.read(n+1);assert len(raw)==n
 transferred+=n
 return raw,int(c)
def acquire(u,date,label):
 head,total=get(u,0,65535);rec=dict(url=u,source_bytes=total,ranges=[dict(lo=0,hi=65535,sha256=hashlib.sha256(head).hexdigest())])
 # Leave source missing bytes sparse, inspect native TIFF tags via GDAL
 # (native file header contains offsets/bytecounts). No remote GDAL access.
 path=out/(date+'-'+label+'-sparse.tif')
 with path.open('wb') as f:f.write(head);f.truncate(total)
 assert head[:2] in [b'II',b'MM'];byte='<' if head[:2]==b'II' else '>'
 assert struct.unpack_from(byte+'H',head,2)[0]==42
 i=struct.unpack_from(byte+'I',head,4)[0];n=struct.unpack_from(byte+'H',head,i)[0]
 tags={}
 for k in range(n):
  off=i+2+12*k;tag,typ,count,field=struct.unpack_from(byte+'HHII',head,off)
  size={1:1,3:2,4:4}.get(typ,0)*count
  if tag in (256,257,322,323,324,325):
   assert typ in (3,4) and size>0
   st=off+8 if size<=4 else field
   assert st+size<=len(head)
   tags[tag]=struct.unpack_from(byte+str(count)+('H' if typ==3 else 'I'),head,st)
 ds=gdal.Open(str(path));gt=ds.GetGeoTransform();w,h=ds.RasterXSize,ds.RasterYSize
 assert abs(gt[1]-20)<1e-6 and abs(gt[5]+20)<1e-6 and abs(gt[2])+abs(gt[4])<1e-9
 # Entire tiny material region plus source support border.
 x0=int(np.floor((W[0]-gt[0])/20));x1=int(np.ceil((W[2]-gt[0])/20));y0=int(np.floor((gt[3]-W[3])/20));y1=int(np.ceil((gt[3]-W[1])/20))
 if not (0<=x0<x1<=w and 0<=y0<y1<=h):
  rec['covers_crop']=False;records.append(rec);ds=None;return None
 tw,th=tags[322][0],tags[323][0];ntx=(w+tw-1)//tw
 tileids=[j*ntx+k for j in range(y0//th,(y1-1)//th+1) for k in range(x0//tw,(x1-1)//tw+1)]
 ds=None
 for k in tileids:
  lo=tags[324][k];hi=lo+tags[325][k]-1
  if hi<65536:continue
  b,_=get(u,lo,hi,total)
  with path.open('r+b') as f:f.seek(lo);f.write(b)
  rec['ranges'].append(dict(lo=lo,hi=hi,sha256=hashlib.sha256(b).hexdigest()))
 ds=gdal.Open(str(path));a=ds.ReadAsArray(x0,y0,x1-x0,y1-y0);g=(gt[0]+20*x0,20.,0.,gt[3]-20*y0,0.,-20.)
 rec.update(covers_crop=True,window=[x0,y0,x1-x0,y1-y0],native_grid=g,classes={str(k):int(v) for k,v in zip(*np.unique(a,return_counts=True))});records.append(rec);ds=None
 return a,g
dates=['2024-10-28','2024-11-07','2024-11-17'];results=[]
for date in dates:
 assets=source['dates'][date]['bands']['scl']['assets'];selected=[x['href'] for x in assets if '/45/R/VM/' in x['href']]
 assert len(selected)==1
 r=acquire(selected[0],date,'VM')
 if r is None:
  selected=[x['href'] for x in assets if '/45/R/VL/' in x['href']];assert len(selected)==1;r=acquire(selected[0],date,'VL')
 assert r is not None;A,g=r;results.append((A,g))
 f=out/(date+'-native-crop.tif');ds=gdal.GetDriverByName('GTiff').Create(str(f),A.shape[1],A.shape[0],1,gdal.GDT_Byte,options=['COMPRESS=DEFLATE']);ds.SetGeoTransform(g)
 from osgeo import osr
 S=osr.SpatialReference();S.ImportFromEPSG(32645);ds.SetProjection(S.ExportToWkt());ds.GetRasterBand(1).WriteArray(A);ds=None
 print(date,A.shape,np.unique(A,return_counts=True),flush=True)
assert all(x[1]==results[0][1] and x[0].shape==results[0][0].shape for x in results)
S=np.logical_and.reduce([x[0]==11 for x in results]);summary=dict(source='Contains modified Copernicus Sentinel data 2024, same exact prior public CP017 source URLs and dates; native SCL 20m. No exact local material or current state.',transferred_bytes=transferred,max=cap,ranges=records,crop_native_grid=results[0][1],three_date_snow_cells=int(S.sum()),three_date_bare_cells=int(np.logical_and.reduce([x[0]==5 for x in results]).sum()),total_cells=int(S.size),crops=[dict(path=str(out/(date+'-native-crop.tif')),sha256=hashlib.sha256((out/(date+'-native-crop.tif')).read_bytes()).hexdigest()) for date in dates])
(d/'cp078-scl-acquisition.json').write_text(json.dumps(summary,indent=2));print('total transfer',transferred,'three-date snow',S.sum(),S.size,flush=True)
