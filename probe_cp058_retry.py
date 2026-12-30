#!/usr/bin/env python3
"""One bounded official metadata attempt per file, no whole asset."""
from pathlib import Path
import hashlib,json,urllib.request
p=Path(__file__).parent/'data/cp058-source-header'; entries=[]
for name,start,end,label in [('2015_Ortho.tif',27468026,27471148,'tail'),('2015_DEM.tif',0,524287,'prefix')]:
 cap=end-start+1
 req=urllib.request.Request('https://hs.pangaea.de/Maps/Ngozumpa_Glacier/'+name,headers={'Range':f'bytes={start}-{end}','Accept-Encoding':'identity','User-Agent':'Everest research terrain metadata probe'})
 try:
  with urllib.request.urlopen(req,timeout=25) as r:
   h={k:v for k,v in r.headers.items() if k.lower() not in ('set-cookie','cookie','authorization','x-cid')}; status=r.status;n=int(h.get('Content-Length',h.get('content-length','0')))
   if status!=206 or not 0<n<=cap: entries.append(dict(name=name,status=status,headers=h,scope='Not bounded partial; no body retained'));continue
   cr=h.get('Content-Range',h.get('content-range',''));assert cr.startswith(f'bytes {start}-'),cr
   b=r.read(cap+1);assert len(b)==n and len(b)<=cap
   f=p/(name+'.'+label);f.write_bytes(b); entries.append(dict(name=name,status=status,headers=h,bytes=len(b),sha256=hashlib.sha256(b).hexdigest(),range_start=start,range_requested_end=end,scope='Exact partial bytes only; no complete asset hash or valid pixel claim'))
 except Exception as e:entries.append(dict(name=name,error=str(e),scope='No body retained'))
 (p/'retry-report.json').write_text(json.dumps(entries,indent=2))
print(json.dumps(entries,indent=2))
