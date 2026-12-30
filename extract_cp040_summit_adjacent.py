#!/usr/bin/env python3
"""Extract selected stored ZIP member with bounded ranges and exact CRC."""
from pathlib import Path
from urllib.request import Request,urlopen
import struct,json,hashlib,binascii,sys
p=Path(__file__).parent;d=p/'data';index=json.load(open(d/'cp040-summit-adjacent-index.json'))
for v in index:
 kind=v['kind'];e=v['entry'];dest=d/('cp040-adjacent-'+kind+'.tif')
 if len(sys.argv)>1 and kind!=sys.argv[1]:continue
 assert 0<e['compressed']<=24_000_000 and e['method']==0 and e['compressed']==e['size']
 def get(a,b):
  assert 0<b-a+1<=5_000_000
  with urlopen(Request(v['url'],headers={'Range':f'bytes={a}-{b}'}),timeout=90) as r:
   assert r.status==206 and r.headers.get('Content-Range')==f'bytes {a}-{b}/{v["size"]}'
   x=r.read(b-a+1)
  assert len(x)==b-a+1;return x
 if not dest.exists():
  o=e['offset'];h=get(o,o+29);x=struct.unpack('<4s5H3L2H',h);assert x[0]==b'PK\x03\x04' and x[3]==0
  start=o+30+x[-2]+x[-1];b=bytearray();i=0
  while i<e['compressed']:
   n=min(4_000_000,e['compressed']-i);b.extend(get(start+i,start+i+n-1));i+=n;print(kind,'bytes',i,'/',e['compressed'],flush=True)
  assert len(b)==e['size'] and binascii.crc32(b)&0xffffffff==e['crc'];dest.write_bytes(b)
 raw=dest.read_bytes();assert len(raw)==e['size'] and binascii.crc32(raw)&0xffffffff==e['crc']
 rec={**v,'retrieved_member_sha256':hashlib.sha256(raw).hexdigest(),'verified_zip_crc32':e['crc'],'local_member':str(dest.relative_to(p))}
 (d/f'cp040-adjacent-{kind}-range-verification.json').write_text(json.dumps(rec,indent=2)+'\n')
 print('verified',kind,len(raw),rec['retrieved_member_sha256'],flush=True)
