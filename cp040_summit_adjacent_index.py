#!/usr/bin/env python3
"""List publicly licensed publisher ZIP entries by bounded HTTP Range only."""
from pathlib import Path
from urllib.request import Request,urlopen
import zipfile,io,json,hashlib
p=Path(__file__).parent;d=p/'data';m=json.load(open(d/'cp032-nepaldtm-metadata.json'));assert m['metadata']['license']['id']=='cc-by-4.0' and m['metadata']['access_right']=='open'
class Remote(io.RawIOBase):
 def __init__(self,url,N):self.url=url;self.N=N;self.pos=0;self.received=0
 def seekable(self):return True
 def readable(self):return True
 def tell(self):return self.pos
 def seek(self,n,w=0):self.pos=n if w==0 else self.pos+n if w==1 else self.N+n;return self.pos
 def read(self,n=-1):
  if n<0:n=self.N-self.pos
  n=min(n,self.N-self.pos)
  if n<=0:return b''
  assert n<10_000_000
  a,b=self.pos,self.pos+n-1
  with urlopen(Request(self.url,headers={'Range':f'bytes={a}-{b}'}),timeout=35) as r:
   assert r.status==206 and r.headers.get('Content-Range')==f'bytes {a}-{b}/{self.N}',(r.status,r.headers.get('Content-Range'))
   raw=r.read(n)
  assert len(raw)==n;self.pos+=n;self.received+=n;return raw
out=[]
for kind in ['aux','dem']:
 f=next(x for x in m['files'] if x['key']==f'NepalDTM_v2.1_{kind}_cog.zip')
 q=Remote(f['links']['self'],f['size'])
 print('index',kind,flush=True)
 with zipfile.ZipFile(q) as z:
  files=[x for x in z.infolist() if x.filename.endswith('E0480N3072_'+kind+'.tif')]
  print('selected',[(x.filename,x.compress_size,x.file_size) for x in files], 'index bytes',q.received,flush=True)
  assert len(files)==1
  x=files[0];out.append({'kind':kind,'url':q.url,'size':q.N,'received_index_bytes':q.received,'entry':{'filename':x.filename,'compressed':x.compress_size,'size':x.file_size,'offset':x.header_offset,'method':x.compress_type,'crc':x.CRC}})
 (d/'cp040-summit-adjacent-index.json').write_text(json.dumps(out,indent=2)+'\n')
