#!/usr/bin/env /usr/bin/python3
"""Restore exact public previous checkpoint dependency files, no mesh build."""
import pathlib,json,urllib.request,hashlib,concurrent.futures
p=pathlib.Path(__file__).parent;T={t['path']:t for t in json.load(open(p/'data/cp064-recovery-input-manifest.json'))['tree']};commit='8c76ef61034c6869800e31d884c2c80fce444779'
files=['mesh-lod.js','everest-cp019.html.gz.part-00','everest-cp019.html.gz.part-01','everest-cp019.html.gz.part-02','data/cp032-source-audit.json','data/cp032-nepaldtm-dem.tif','data/cp032-nepaldtm-aux.tif','data/cp034-source-alignment-report.json','data/cp034-pleiades-crop-acquisition.json','data/cp034-pleiades-2017-crop.tif','data/cp036-scenic-vista.json','data/cp037-snow-scan-report.json','data/cp037-snow02-256-height.u16','data/cp038-region-report.json','data/cp038-transition-mask.json','data/cp040-peak-baseline.json','data/cp040-far-acquisition.json','data/cp040-far-tiles.zip','data/cp043-source-audit.json','data/cp043-native-dem.tif','data/cp043-native-aux.tif','data/cp043-rgi1999-mask.tif','data/cp043-glacier-views.json','data/cp045-source-audit.json','data/cp045-near-dem.tif','data/cp045-near-aux.tif','data/cp045-harmonic-audit.json','data/cp045-harmonic-inferred-mask.tif','data/cp045-harmonic-height.tif','data/cp045-harmonic-eye-report.json','data/cp047-turned-source-report.json','data/cp047-visible-source-audit.json','data/cp047-turned-aux.tif','data/cp047-turned-dem.tif','data/cp049-landform-source-report.json','data/cp049-peak-visible-source-audit.json','data/cp049-landform-dem.tif','data/cp049-landform-aux.tif','data/cp051-multisector-source-report.json','data/cp051-multisector-visible-audit.json',*[f'data/cp051-sector{i}-{k}.tif' for i in [1,2,3] for k in ['dem','aux']],'data/cp022-sky-hdr.json']
def verify(f,b):return len(b)==T[f]['size'] and hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()==T[f]['sha']
def fetch(f):
 q=p/f;q.parent.mkdir(exist_ok=True,parents=True)
 if q.exists() and verify(f,q.read_bytes()):return dict(path=f,bytes=T[f]['size'],git_blob_sha=T[f]['sha'],sha256=hashlib.sha256(q.read_bytes()).hexdigest(),reused=True)
 for attempt in range(2):
  try:
   b=urllib.request.urlopen('https://raw.githubusercontent.com/SamS581/mount-everest/'+commit+'/'+f,timeout=45).read(T[f]['size']+1)
   assert verify(f,b),f;q.write_bytes(b);print('verified',f,len(b),flush=True);return dict(path=f,bytes=T[f]['size'],git_blob_sha=T[f]['sha'],sha256=hashlib.sha256(b).hexdigest(),reused=False)
  except Exception as e:
   if attempt:raise
   print('retry',f,type(e).__name__,flush=True)
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:items=list(pool.map(fetch,files))
(p/'data/cp064-exact-input-restore.json').write_text(json.dumps({'immutable_commit':commit,'inputs':items,'bytes':sum(q['bytes'] for q in items)},indent=2));print('complete',len(items),sum(q['bytes'] for q in items),flush=True)
