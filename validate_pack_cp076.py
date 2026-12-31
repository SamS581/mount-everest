#!/usr/bin/env python3
"""Archive native raw proof after each individual authorized phase."""
from pathlib import Path
import sys,json,hashlib,tarfile
import numpy as np
from PIL import Image
p=Path('.');d=p/'data';mode=sys.argv[1];assert mode in ('baseline','mask','candidate')
def sha(f):return hashlib.file_digest(f.open('rb'),'sha256').hexdigest()
files=[p/f'egl-cp076-{mode}-report.json'];r=json.load(open(files[0]));assert len(r['actualRenders'])==5 and all(x['glError']==0 for x in r['actualRenders'])
prior=json.load(open(d/'cp037-visual-validation.json'))['comparisons']
rows=[]
for i in range(1,6):
 f=p/f'egl-cp076-{mode}-view-{i}.png';files.append(f);a=np.asarray(Image.open(f).convert('RGB'));assert a.shape==(450,800,3)
 row=dict(view=i,sha256=sha(f))
 if mode=='baseline':
  row.update(prior_expected_sha256=prior[i-1]['raw_sha256'][1],exact_prior=sha(f)==prior[i-1]['raw_sha256'][1])
 elif mode=='mask':
  q=(a[:,:,0]>127);assert np.all(a[:,:,1:]==0) and np.all((a[:,:,0]==0)|(a[:,:,0]==255))
  row.update(eligible_fraction=float(q.mean()),eligible_pixels=int(q.sum()))
 else:
  b=np.asarray(Image.open(p/f'egl-cp076-baseline-view-{i}.png').convert('RGB'));m=np.asarray(Image.open(p/f'egl-cp076-mask-view-{i}.png').convert('RGB'))[:,:,0]>127
  delta=np.abs(a.astype(np.int16)-b.astype(np.int16));ch=np.any(delta!=0,axis=-1);row.update(exact_outside=int((ch&~m).sum())==0,changed_outside_pixels=int((ch&~m).sum()),eligible_fraction=float(m.mean()),changed_fraction=float(ch.mean()),eligible_mean_abs_rgb=float(delta[m].mean()) if m.any() else None)
 rows.append(row)
gate=(all(x['exact_prior'] for x in rows) if mode=='baseline' else rows[0]['eligible_pixels']==0 and all(x['eligible_fraction']>=.10 for x in rows[1:]) if mode=='mask' else all(x['exact_outside'] for x in rows))
rep=d/f'cp076-{mode}-validation.json';rep.write_text(json.dumps(dict(scope='Actual exact native source-scoped fixed five-view proof; color changes not accuracy or photographic ground truth; no browser/current/site access claim.',mode=mode,rows=rows,gate=bool(gate)),indent=2));files.append(rep)
m=d/f'cp076-{mode}-proof-manifest.json';m.write_text(json.dumps(dict(files=[dict(path=str(f),bytes=f.stat().st_size,sha256=sha(f)) for f in files]),indent=2));out=p/f'Everest-CP076-{mode}-proof.tar.gz'
with tarfile.open(out,'w:gz',compresslevel=1) as t:
 for f in files+[m]:t.add(f,arcname=str(f),recursive=False)
with tarfile.open(out,'r:gz') as t:
 for v in json.load(open(m))['files']:assert hashlib.file_digest(t.extractfile(v['path']),'sha256').hexdigest()==v['sha256']
print(rep.read_text());print(json.dumps(dict(bytes=out.stat().st_size,sha256=sha(out),md5=hashlib.file_digest(out.open('rb'),'md5').hexdigest())))
if not gate:raise SystemExit(2)
