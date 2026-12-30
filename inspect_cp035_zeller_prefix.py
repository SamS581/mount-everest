#!/usr/bin/env python3
"""Official open ZIP prefix feasibility, strict total <=2MB source transfer."""
from pathlib import Path
from urllib.request import Request,urlopen
import zipfile,io,json,hashlib,struct,zlib
p=Path(__file__).parent;d=p/'data';m=json.load(open(d/'cp035-zeller-metadata.json'));assert m['metadata']['license']['id']=='cc-by-4.0' and m['metadata']['access_right']=='open'
f=next(x for x in m['files'] if x['key']=='Drone surveys.zip');u=f['links']['self'];N=f['size'];assert N==4883253856
BUDGET=2_000_000
class Remote(io.RawIOBase):
 def __init__(self):self.pos=0;self.received=0;self.requests=[]
 def seekable(self):return True
 def readable(self):return True
 def tell(self):return self.pos
 def seek(self,n,w=0):self.pos=n if w==0 else self.pos+n if w==1 else N+n;return self.pos
 def read(self,n=-1):
  if n<0:n=N-self.pos
  n=min(n,N-self.pos)
  if n<=0:return b''
  assert self.received+n<=BUDGET
  a,b=self.pos,self.pos+n-1
  with urlopen(Request(u,headers={'Range':f'bytes={a}-{b}'}),timeout=45) as r:
   assert r.status==206 and r.headers.get('Content-Range')==f'bytes {a}-{b}/{N}'
   raw=r.read(n)
  assert len(raw)==n;self.pos+=n;self.received+=n
  self.requests.append({'start':a,'end':b,'bytes':n,'sha256':hashlib.sha256(raw).hexdigest()})
  return raw
z=Remote()
with zipfile.ZipFile(z) as Z:
 e=next(x for x in Z.infolist() if x.filename=='Drone surveys/Khumbu_Ortho_5cm.tif')
 assert e.compress_type==8 and e.compress_size==2036982618 and e.file_size==2081634180 and e.CRC==4141928896
 offset=e.header_offset
z.seek(offset);h=z.read(30);lh=struct.unpack('<4s5H3L2H',h);assert lh[0]==b'PK\x03\x04' and lh[3]==8
payload=offset+30+lh[-2]+lh[-1];z.seek(payload)
# no additional download beyond this one payload prefix.
prefix=z.read(min(1_900_000,BUDGET-z.received));dec=zlib.decompressobj(-15);raw=dec.decompress(prefix,8_000_000)
assert not dec.eof
print('decoded prefix',len(raw),'source bytes',z.received,flush=True)
result={'doi':'https://doi.org/10.5281/zenodo.10463250','license':'CC BY4.0','source':'Zeller et al. (2024), official publisher distribution','archive_url':u,'archive_bytes':N,'zip_entry':e.filename,'zip_entry_compressed_bytes':e.compress_size,'zip_entry_uncompressed_bytes':e.file_size,'declared_whole_entry_crc32_not_verified':e.CRC,'local_payload_offset':payload,'range_requests':z.requests,'downloaded_source_bytes_total':z.received,'compressed_prefix_sha256':hashlib.sha256(prefix).hexdigest(),'decompressed_prefix_bytes':len(raw),'decoded_prefix_sha256':hashlib.sha256(raw).hexdigest(),'full_integrity_verified':False,'partial_prefix_only':True,'IFDs':[]}
end='< ' if False else '<' if raw[:2]==b'II' else '>' if raw[:2]==b'MM' else None
assert end is not None
magic=struct.unpack_from(end+'H',raw,2)[0];result['tiff_magic']=magic
large=magic==43;assert magic in [42,43]
if large:assert struct.unpack_from(end+'HH',raw,4)==(8,0)
first=struct.unpack_from(end+('Q' if large else 'I'),raw,8 if large else 4)[0]
sizes={1:1,2:1,3:2,4:4,5:8,6:1,7:1,8:2,9:4,10:8,11:4,12:8,13:4,16:8,17:8,18:8}
fmts={1:'B',3:'H',4:'I',6:'b',7:'B',8:'h',9:'i',11:'f',12:'d',13:'I',16:'Q',17:'q',18:'Q'}
def ifd(ptr):
 nsz=8 if large else 2;esz=20 if large else 12;arrsz=8 if large else 4
 if ptr+nsz>len(raw):return {'offset':ptr,'accessible':False},[]
 n=struct.unpack_from(end+('Q' if large else 'H'),raw,ptr)[0]
 if n>4096 or ptr+nsz+n*esz+arrsz>len(raw):return {'offset':ptr,'accessible':False,'entry_count':n},[]
 out={'offset':ptr,'accessible':True,'entry_count':n,'tags':{}}
 # Include layout and georef only; don't record pixel values.
 for j in range(n):
  a=ptr+nsz+j*esz;t,typ=struct.unpack_from(end+'HH',raw,a);cnt=struct.unpack_from(end+('Q' if large else 'I'),raw,a+4)[0]
  sz=sizes.get(typ,0)*cnt
  if sz==0:continue
  pos=a+esz-arrsz;vptr=pos if sz<=arrsz else struct.unpack_from(end+('Q' if large else 'I'),raw,pos)[0]
  if t not in [254,256,257,258,259,262,273,277,278,279,284,322,323,324,325,330,33550,33922,34735,34736,34737,42113]:continue
  p0={'count':cnt,'value_range':[vptr,vptr+sz],'accessible':vptr+sz<=len(raw)}
  if p0['accessible']:
   v=raw[vptr:vptr+sz]
   if typ==2:p0['value']=v.decode(errors='replace').strip('\x00')
   elif typ in fmts:
    vl=struct.unpack(end+str(cnt)+fmts[typ],v)
    if len(vl)<=48:p0['value']=list(vl)
    else:p0.update({'first_8':list(vl[:8]),'min':min(vl),'max':max(vl),'last_8':list(vl[-8:])})
  out['tags'][str(t)]=p0
 child=out['tags'].get('330',{}).get('value',[])
 nex=struct.unpack_from(end+('Q' if large else 'I'),raw,ptr+nsz+n*esz)[0]
 return out,[x for x in [nex]+child if x]
todo=[first];done=set()
while todo and len(done)<16:
 ptr=todo.pop(0)
 if ptr in done:continue
 done.add(ptr);a,ch=ifd(ptr);result['IFDs'].append(a);todo.extend(ch)
# Geographically registered complete overview must have a full set of
# tile/strip offsets/sizes all inside prefix and explicit geographic extent.
# Never decode or export under incomplete metadata/integrity.
for a in result['IFDs']:
 tags=a.get('tags',{});o=tags.get('324',tags.get('273',{}));c=tags.get('325',tags.get('279',{}))
 if o.get('accessible') and c.get('accessible') and o.get('count')==c.get('count'):
  maximum=o.get('max',max(o.get('value',[0])));ms=c.get('max',max(c.get('value',[0])))
  a['conservative_all_pixel_bytes_accessible']=bool(maximum+ms<=len(raw))
 else:a['conservative_all_pixel_bytes_accessible']=False
result['feasibility']='No image decoded/exported; assess layout and geographic tags. A complete source preview requires independently verifiable registered overview, not partial tiles or full member CRC claim.'
(d/'cp035-zeller-prefix-layout.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result,indent=2))
