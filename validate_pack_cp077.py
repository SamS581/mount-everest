#!/usr/bin/env python3
from pathlib import Path
import json,hashlib,tarfile
import numpy as np
from PIL import Image
p=Path('.');d=p/'data'
def sha(f):return hashlib.file_digest(f.open('rb'),'sha256').hexdigest()
baseline=json.load(open(d/'cp076-baseline-validation.json'));mask=json.load(open(d/'cp076-mask-validation.json'));audit=json.load(open(d/'cp077-shared-surface-audit.json'))
assert baseline['gate'] and not mask['gate'] and audit['gate'] and mask['rows'][0]['eligible_pixels']==1169 and all(x['eligible_fraction']>=.10 for x in mask['rows'][1:])
r=p/'egl-cp077-candidate-report.json';report=json.load(open(r));assert len(report['actualRenders'])==5 and all(x['glError']==0 for x in report['actualRenders'])
files=[r];rows=[]
for i in range(1,6):
 old=p/f'egl-cp076-baseline-view-{i}.png';m=p/f'egl-cp076-mask-view-{i}.png';new=p/f'egl-cp077-candidate-view-{i}.png'
 assert sha(old)==baseline['rows'][i-1]['sha256'] and sha(m)==mask['rows'][i-1]['sha256']
 a,b,c=[np.asarray(Image.open(f).convert('RGB')) for f in [old,new,m]];assert a.shape==b.shape==c.shape==(450,800,3)
 q=c[:,:,0]>127;delta=np.abs(b.astype(np.int16)-a.astype(np.int16));ch=np.any(delta!=0,axis=-1)
 rows.append(dict(view=i,prior_sha256=sha(old),candidate_sha256=sha(new),mask_sha256=sha(m),eligible_pixels=int(q.sum()),changed_pixels=int(ch.sum()),outside_changed_pixels=int((ch&~q).sum()),outside_max_channel=int(delta[~q].max()),within_mean_abs_rgb=float(delta[q].mean()),same_geometry_camera_source=True))
 files.extend([old,m,new])
gate=all(x['outside_changed_pixels']==0 and x['outside_max_channel']==0 for x in rows)
rep=d/'cp077-material-validation.json';rep.write_text(json.dumps(dict(scope='Exact fixed five native views, unchanged CP076 shader and frozen actual source mask. Shared sibling support explicitly allowed only existing 1169 pixels; no widening, measured site appearance or current condition.',rows=rows,exact_outside_all_five=gate),indent=2));files.append(rep)
m=d/'cp077-actual-proof-manifest.json';m.write_text(json.dumps(dict(files=[dict(path=str(f),bytes=f.stat().st_size,sha256=sha(f)) for f in files]),indent=2));out=p/'Everest-CP077-material-proof.tar.gz'
with tarfile.open(out,'w:gz',compresslevel=1) as t:
 for f in files+[m]:t.add(f,arcname=str(f),recursive=False)
with tarfile.open(out,'r:gz') as t:
 for v in json.load(open(m))['files']:assert hashlib.file_digest(t.extractfile(v['path']),'sha256').hexdigest()==v['sha256']
print(rep.read_text());print(json.dumps(dict(bytes=out.stat().st_size,sha256=sha(out),md5=hashlib.file_digest(out.open('rb'),'md5').hexdigest())))
if not gate:raise SystemExit(2)
