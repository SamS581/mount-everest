#!/usr/bin/env python3
"""Read bounded official open TIFF metadata; no full archive."""
from pathlib import Path
from urllib.request import Request,urlopen
import struct,json,hashlib
p=Path(__file__).parent;d=p/'data';meta=json.load(open(d/'cp034-pleiades-metadata.json'));assert meta['metadata']['access_right']=='open' and meta['metadata']['license']['id']=='cc-by-4.0'
f=meta['files'][0];u=f['links']['self'];N=f['size']
def get(a,b):
 assert 0<=a<=b<N and b-a+1<=5_000_000
 with urlopen(Request(u,headers={'Range':f'bytes={a}-{b}'}),timeout=60) as r:
  assert r.status==206 and r.headers.get('Content-Range')==f'bytes {a}-{b}/{N}',(r.status,r.headers.get('Content-Range'))
  ar=r.read(b-a+1)
 assert len(ar)==b-a+1;return ar
blob=get(0,16383);assert blob[:4]==b'II*\x00'
ifd=struct.unpack_from('<I',blob,4)[0];n=struct.unpack_from('<H',blob,ifd)[0];tags={}
FMT={1:'B',2:'c',3:'H',4:'I',5:'II',6:'b',7:'B',8:'h',9:'i',10:'ii',11:'f',12:'d'}
for i in range(n):
 offset=ifd+2+i*12;t,typ,cnt=struct.unpack_from('<HHI',blob,offset)
 item=FMT[typ];size=struct.calcsize('<'+item)*cnt
 ptr=struct.unpack_from('<I',blob,offset+8)[0]
 v=blob[offset+8:offset+8+size] if size<=4 else blob[ptr:ptr+size] if ptr+size<=len(blob) else get(ptr,ptr+size-1)
 if typ==2:val=v.rstrip(b'\x00').decode(errors='replace')
 elif typ in (5,10):val=list(struct.unpack('<'+item*cnt,v))
 else:val=list(struct.unpack('<'+item*cnt,v))
 tags[str(t)]={'type':typ,'count':cnt,'value':val}
 print(t,typ,cnt,str(val)[:200],flush=True)
result={'source_url':u,'source_bytes':N,'publisher_md5':f['checksum'],'header_range_bytes':len(blob),'header_range_sha256':hashlib.sha256(blob).hexdigest(),'ifd_offset':ifd,'tags':tags,'license':'CC BY 4.0','source':'Etienne Berthier, Pléiades DEM 23 March 2017, DOI https://doi.org/10.5281/zenodo.6979691'}
(d/'cp034-pleiades-header.json').write_text(json.dumps(result,indent=2)+'\n')
