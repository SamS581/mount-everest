#!/usr/bin/env python3
"""Bounded official public TIFF prefix only (max 512KiB/file); no full assets."""
from pathlib import Path
import urllib.request, json, hashlib
p=Path(__file__).parent/'data/cp058-source-header'
report=[]
for name in ['2015_DEM.tif','2015_Ortho.tif']:
 url='https://hs.pangaea.de/Maps/Ngozumpa_Glacier/'+name
 req=urllib.request.Request(url,headers={'Range':'bytes=0-524287','Accept-Encoding':'identity','User-Agent':'Everest research terrain metadata probe'})
 try:
  r=urllib.request.urlopen(req,timeout=25)
  headers={k:v for k,v in r.headers.items() if k.lower() not in ("set-cookie","cookie","x-cid","authorization")};status=r.status
  n=int(headers.get('Content-Length',headers.get('content-length','0')))
  if status!=206 or n>524288 or n==0:
   r.close();report.append(dict(name=name,status=status,headers=headers,scope='Not partial or not bounded; no body retained'));continue
  b=r.read(524289);r.close();assert len(b)<=524288 and len(b)==n
  f=p/(name+'.prefix');f.write_bytes(b)
  report.append(dict(name=name,status=status,headers=headers,prefix_bytes=len(b),sha256=hashlib.sha256(b).hexdigest(),scope='Exact partial prefix only, no entire asset hash or pixel integrity'))
 except Exception as e: report.append(dict(name=name,error=str(e),scope='No body retained'))
 (p/'probe-report.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report,indent=2))
