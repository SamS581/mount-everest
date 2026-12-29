#!/usr/bin/env python3
"""Bounded range-only retrieval of official CC BY 3.0 historical debris dataset.
Do not download full global archive. Verify ZIP CRC for each extracted member.
"""
from pathlib import Path
from urllib.request import Request,urlopen
import struct,json,zlib,hashlib,binascii
d=Path(__file__).parent/'data'/'glacier-cache';d.mkdir(exist_ok=True);m=json.load(open(d.parent/'gfz-zip-directory.json'));url=m['url'];N=m['size']
selected=[e for e in m['entries'] if '/15_rgi60_SouthAsiaEast_' in e['name']]
assert len(selected)==3 and sum(e['compressed'] for e in selected)<16_000_000
def get(a,b):
 assert b-a+1<16_000_000
 with urlopen(Request(url,headers={'Range':f'bytes={a}-{b}'}),timeout=60) as r:
  assert r.status==206 and r.headers.get('Content-Range')==f'bytes {a}-{b}/{N}'
  raw=r.read(b-a+1)
  assert len(raw)==b-a+1
  return raw
out=[]
for e in selected:
 dest=d/Path(e['name']).name
 if dest.exists():raw=dest.read_bytes()
 else:
  o=e['offset'];h=get(o,o+29);x=struct.unpack('<4s5H3L2H',h);assert x[0]==b'PK\x03\x04' and x[3]==e['method']
  start=o+30+x[-2]+x[-1];cmp=get(start,start+e['compressed']-1)
  raw=zlib.decompress(cmp,-15);dest.write_bytes(raw)
 assert len(raw)==e['size'] and binascii.crc32(raw)&0xffffffff==e['crc']
 out.append({**e,'sha256':hashlib.sha256(raw).hexdigest()});print(dest,len(raw),flush=True)
rec={'url':url,'global_archive_bytes':N,'retrieved_compressed_member_bytes':sum(e['compressed'] for e in selected),'members':out,'source':'Scherler, Dirk; Wulf, Hendrik; Gorelick, Noel (2018): Supraglacial Debris Cover. GFZ Data Services. https://doi.org/10.5880/GFZ.3.3.2018.005','license':'CC BY 3.0 https://creativecommons.org/licenses/by/3.0/','limit':'RGI6 region 15 source polygons from Landsat 8 2013–2017 NDSI classification, historic estimated debris extent, not current or fine morphology. Only a bounded regional subset was transferred.'}
(d/'gfz-acquisition.json').write_text(json.dumps(rec,indent=2)+'\n')
