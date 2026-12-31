#!/usr/bin/env python3
from pathlib import Path
import json,hashlib,tarfile
from PIL import Image
import numpy as np
p=Path('.')
def sha(f):return hashlib.file_digest(f.open('rb'),'sha256').hexdigest()
r=p/'egl-cp071-material-lod-report.json';data=json.load(open(r));assert len(data['actualRenders'])==3 and all(x['glError']==0 for x in data['actualRenders'])
files=[r];rows=[]
for i in range(1,4):
 old=p/f'egl-cp069-candidate-view-{i}.png';new=p/f'egl-cp071-material-lod-view-{i}.png';mask=p/f'egl-cp070-source-mask-view-{i}.png'
 a,b,m=[np.array(Image.open(x).convert('RGB')) for x in (old,new,mask)];assert a.shape==b.shape==m.shape==(450,800,3)
 ok=m[:,:,0]>127;d=np.abs(a.astype(np.int16)-b.astype(np.int16));ch=np.any(d>0,axis=-1)
 rows.append(dict(view=i,eligible=float(ok.mean()),changed=float(ch.mean()),changed_outside_pixels=int((ch&~ok).sum()),outside_max=int(d[~ok].max()),inside_mean_abs_rgb=float(d[ok].mean()),outside_previous_detail_pixels=int((ch&ok&~(m[:,:,2]>127)).sum()),prior_sha256=sha(old),candidate_sha256=sha(new),mask_sha256=sha(mask)))
 files.extend([old,new,mask])
report=p/'data/cp071-material-lod-validation.json';report.write_text(json.dumps(dict(scope='Same absolute camera, original geometry, source material only; no photographic or physical site accuracy metric.',rows=rows,outside_exact=all(x['changed_outside_pixels']==0 for x in rows)),indent=2));files.append(report)
m=p/'data/cp071-material-lod-proof-manifest.json';m.write_text(json.dumps(dict(files=[dict(path=str(f),bytes=f.stat().st_size,sha256=sha(f)) for f in files]),indent=2));out=p/'Everest-CP071-material-lod-proof.tar.gz'
with tarfile.open(out,'w:gz',compresslevel=1) as t:
 for f in files+[m]:t.add(f,arcname=str(f),recursive=False)
with tarfile.open(out,'r:gz') as t:
 for v in json.load(open(m))['files']:assert hashlib.file_digest(t.extractfile(v['path']),'sha256').hexdigest()==v['sha256']
print(report.read_text());print(json.dumps(dict(bytes=out.stat().st_size,sha256=sha(out),md5=hashlib.file_digest(out.open('rb'),'md5').hexdigest())))
