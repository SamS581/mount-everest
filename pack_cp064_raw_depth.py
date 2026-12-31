#!/usr/bin/env python3
from pathlib import Path
import tarfile,hashlib,json
p=Path('.');d=p/'data'
files=['cp064-near-sun-depth.png','cp064-far-sun-depth.png','cp064-near-depth-report.json','cp064-far-depth-report.json','cp064-held-low-sun-validation.json','cp064-coordinate-raw-restore.json']
def sha(q):return hashlib.file_digest(q.open('rb'),'sha256').hexdigest()
expected=['1e376ba95cd6c7d46aa2f10c37fa99eec6058a9423221f8010ff1c6a0bd5d72a','21576881fe63baccaf7c4ecfcb33856bb4b9a1d19f3e75aa380282976725e64a']
m=dict(scope='Exact actual generic low-sun depth proof on immutable dated CP051 model; no current conditions, survey accuracy, real access or scene render.',previous_png_hash_parity=[sha(d/f)==h for f,h in zip(files,expected)],files=[dict(path='data/'+f,sha256=sha(d/f),bytes=(d/f).stat().st_size) for f in files])
for name in ('near','far'):
 r=json.load(open(d/f'cp064-{name}-depth-report.json'));assert sha(d/f'cp064-{name}-sun-depth.png')==r['png_sha256']
m['held_gate_passed']=json.load(open(d/'cp064-held-low-sun-validation.json'))['passed']
manifest=d/'cp064-raw-depth-proof-manifest.json';manifest.write_text(json.dumps(m,indent=2))
a=p/'Everest-CP064-raw-depth-proof.tar.gz'
with tarfile.open(a,'w:gz',compresslevel=1) as t:
 for q in [d/f for f in files]+[manifest]:t.add(q,arcname=str(q),recursive=False)
with tarfile.open(a,'r:gz') as t:
 for x in m['files']:
  assert hashlib.file_digest(t.extractfile(x['path']),'sha256').hexdigest()==x['sha256']
print(json.dumps(dict(bytes=a.stat().st_size,sha256=sha(a),md5=hashlib.file_digest(a.open('rb'),'md5').hexdigest(),members=len(m['files']),parity=m['previous_png_hash_parity'],passed=m['held_gate_passed'])),flush=True)
