#!/usr/bin/env /usr/bin/python3
import urllib.request,struct,json,hashlib,concurrent.futures,os
from pathlib import Path
import numpy as np
from osgeo import gdal
from zipfile import ZipFile
gdal.UseExceptions()
P=Path('.')
H=json.load(open('cp083-header-report.json'))
TOTAL=3_100_000
def probe(h):
 kind=h['kind'];base=h['member_data_offset'];source_size=h['member_bytes'];url=f'https://zenodo.org/api/records/24483836/files/NepalDTM_v2.1_{kind}_cog.zip/content'
 total=4387850510 if kind=='dem' else 3006843207
 out=P/f'{kind}-sparse.tif';logs=[];used=0
 with out.open('wb') as f:f.truncate(source_size)
 def get(off,n,label,expect=None):
  nonlocal used
  assert n>0 and used+n<=1_900_000 if kind=='dem' else n>0 and used+n<=1_300_000
  q=urllib.request.Request(url,headers={'Range':f'bytes={off}-{off+n-1}','Accept-Encoding':'identity'})
  with urllib.request.urlopen(q,timeout=45) as r:
   assert r.status==206 and r.headers.get('Content-Range')==f'bytes {off}-{off+n-1}/{total}',(r.status,r.headers.get('Content-Range'))
   b=r.read(n+1);assert len(b)==n
  sha=hashlib.sha256(b).hexdigest();assert expect is None or sha==expect
  used+=n;logs.append({'label':label,'offset':off,'bytes':n,'sha256':sha,'content_range':f'bytes {off}-{off+n-1}/{total}'})
  (P/f'{kind}-{label}.bin').write_bytes(b)
  if off>=base:
   with out.open('r+b') as f:f.seek(off-base);f.write(b)
  return b
 rdict={t['name']:t for t in h['records']}
 def prior(label):
  r=rdict[label];return get(r['offset'],r['bytes'],label,r['sha256'])
 # Metadata only, exact previous hashes and any additional IFD out-of-line tags.
 for label in ['zip-local-header','zip-name','tiff-header','ifd-count','ifd']: prior(label)
 t=(P/f'{kind}-tiff-header.bin').read_bytes();ifd=struct.unpack_from('<I',t,4)[0];b=(P/f'{kind}-ifd.bin').read_bytes();n=(len(b)-4)//12
 tags={};type_sizes={1:1,2:1,3:2,4:4,5:8,6:1,7:1,8:2,9:4,10:8,11:4,12:8,13:4}
 for i in range(n):
  tag,typ,count,val=struct.unpack_from('<HHII',b,12*i);length=type_sizes[typ]*count;tags[tag]=(typ,count,val,length)
  if length>4:
   assert length<=16384 and val+length<min(t[0]-base for t in h['roi_tile_ranges'])
   name=f'tag-{tag}'
   if name in rdict: prior(name)
   else: get(base+val,length,name)
 # Exact compressed source tiles only. No overviews or neighbors beyond ROI.
 for i,(offset,length) in enumerate(h['roi_tile_ranges']): get(offset,length,f'tile-{i}')
 offs=np.fromfile(P/f'{kind}-tag-324.bin',dtype='<u4');counts=np.fromfile(P/f'{kind}-tag-325.bin',dtype='<u4');selected=np.array([int(off-base) for off,_ in h['roi_tile_ranges']]);mask=np.isin(offs,selected);assert mask.sum()==len(selected)
 assert {(int(off+base),int(count)) for off,count in zip(offs[mask],counts[mask])}=={tuple(t) for t in h['roi_tile_ranges']}
 # Derived sparse TIFF: zero only unselected offset/count entries and overview pointer.
 # Source raw tag and tile bytes archived separately; this is not original complete member.
 with out.open('r+b') as f:
  f.seek(ifd+2+n*12);f.write(bytes(4))
  for tag,A in [(324,offs),(325,counts)]:
   f.seek(tags[tag][2]);f.write(np.where(mask,A,0).astype('<u4').tobytes())
 D=gdal.Open(str(out));win=h['roi_pixel_window'];a=D.ReadAsArray(*win);assert a.shape[-2:]==(win[3],win[2]);gt=D.GetGeoTransform();assert gt==(480000.,8.,0.,3120000.,0.,-8.)
 if kind=='dem': assert a.shape==(600,750) and a.dtype==np.float32
 else: assert a.shape==(2,600,750) and a.dtype==np.uint8
 G=D.GetSpatialRef();assert G.GetAuthorityCode(None)=='32645'
 tif=P/f'cp084-native-{kind}.tif';A=gdal.GetDriverByName('GTiff').Create(str(tif),win[2],win[3],1 if kind=='dem' else 2,gdal.GDT_Float32 if kind=='dem' else gdal.GDT_Byte,options=['COMPRESS=DEFLATE','TILED=YES'])
 A.SetProjection(D.GetProjection());A.SetGeoTransform((gt[0]+win[0]*8,8,0,gt[3]-win[1]*8,0,-8))
 for i,Z in enumerate(a[None] if kind=='dem' else a):A.GetRasterBand(i+1).WriteArray(Z)
 A=None;V=gdal.Open(str(tif)).ReadAsArray();assert np.array_equal(a,V,equal_nan=True)
 report={'kind':kind,'total_bytes':used,'range_records':logs,'roi_sha256':hashlib.sha256(tif.read_bytes()).hexdigest(),'source_native_window':win,'full_member_hash_not_reverified':True,'derived_sparse_tiff_not_original_member':True}
 (P/f'cp084-{kind}-report.json').write_text(json.dumps(report,indent=2)+'\n')
 print(json.dumps({'kind':kind,'actual_range_bytes':used,'roi_sha256':report['roi_sha256']}),flush=True);return report
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as ex: reports=list(ex.map(probe,H))
assert sum(r['total_bytes'] for r in reports)<=TOTAL
print('combined bytes',sum(r['total_bytes'] for r in reports),flush=True)
