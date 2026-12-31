#!/usr/bin/env python3
from pathlib import Path
import hashlib,tarfile,json
import numpy as np
from PIL import Image
p=Path('.');files=[p/f'egl-cp070-source-mask-view-{i}.png' for i in range(1,4)]+[p/'egl-cp070-source-mask-report.json']
report=json.load(open(files[-1]));assert len(report['actualRenders'])==3 and all(a['glError']==0 for a in report['actualRenders'])
rows=[]
for f in files[:3]:
 a=np.array(Image.open(f).convert('RGB'));r,g,b=[a[:,:,k]>127 for k in range(3)]
 assert not (r&g).any() and not (b&~r).any()
 rows.append(dict(view=len(rows)+1,qualified_bare=float(r.mean()),qualified_snow=float(g.mean()),eligible_close_bare=float(b.mean()),total_supported_class=float((r|g).mean()),pass_material_gate=bool(b.mean()>=.03 and (r|g).mean()>=.15)))
q=p/'data/cp070-actual-mask-validation.json';q.write_text(json.dumps(dict(scope='Actual native diagnostic masked frame support only; separately dated class source, not material or survey accuracy, no geometry changes.',views=rows,passes_all=all(x['pass_material_gate'] for x in rows)),indent=2));files.append(q)
def sha(f):return hashlib.file_digest(f.open('rb'),'sha256').hexdigest()
m=p/'data/cp070-actual-mask-proof-manifest.json';m.write_text(json.dumps(dict(files=[dict(path=str(f),bytes=f.stat().st_size,sha256=sha(f)) for f in files]),indent=2))
out=p/'Everest-CP070-actual-mask-proof.tar.gz'
with tarfile.open(out,'w:gz',compresslevel=1) as t:
 for f in files+[m]:t.add(f,arcname=str(f),recursive=False)
with tarfile.open(out,'r:gz') as t:
 for v in json.load(open(m))['files']:assert hashlib.file_digest(t.extractfile(v['path']),'sha256').hexdigest()==v['sha256']
print(q.read_text());print(json.dumps(dict(bytes=out.stat().st_size,sha256=sha(out),md5=hashlib.file_digest(out.open('rb'),'md5').hexdigest())))
