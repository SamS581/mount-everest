#!/usr/bin/env python3
"""Restore immutable public predecessor inputs, no mesh build or rendering."""
from pathlib import Path
import hashlib, json, urllib.request, concurrent.futures
p=Path(__file__).parent
r=json.load(open(p/'data/cp064-recovery-input-manifest.json'));s=json.load(open(p/'data/cp064-expected-stage-report-manifest.json'));extra=json.load(open(p/'data/cp064-extra-recovery-inputs.json'))
records=[dict(src=x['path'],dst=x['path'],size=x['size'],sha=x['sha']) for x in r['tree']+extra]
records.extend(dict(src=x['source_path'],dst=x['local_expected_path'],size=x['bytes'],sha=x['git_blob_sha'],sha256=x['sha256']) for x in s['stage_reports'])
def verify(x,b):return len(b)==x['size'] and hashlib.sha1(('blob %d\0'%len(b)).encode()+b).hexdigest()==x['sha'] and ('sha256' not in x or hashlib.sha256(b).hexdigest()==x['sha256'])
def fetch(x):
 q=p/x['dst'];q.parent.mkdir(parents=True,exist_ok=True)
 if q.exists() and verify(x,q.read_bytes()):return dict(**x,reused=True)
 for i in range(2):
  try:
   b=urllib.request.urlopen('https://raw.githubusercontent.com/SamS581/mount-everest/'+r['base_commit']+'/'+x['src'],timeout=45).read(x['size']+1)
   assert verify(x,b),x['src'];q.write_bytes(b);print('verified',x['dst'],x['size'],flush=True);return dict(**x,reused=False)
  except Exception as e:
   if i:raise
   print('retry',x['src'],repr(e),flush=True)
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:items=list(pool.map(fetch,records))
(p/'data/cp064-full-restore-report.json').write_text(json.dumps(dict(commit=r['base_commit'],bytes=sum(x['size'] for x in items),records=items),indent=2))
print('complete',len(items),sum(x['size'] for x in items),flush=True)
