#!/usr/bin/env python3
from pathlib import Path
import tarfile,json,hashlib,sys
p=Path('.');mode=sys.argv[1];assert mode in ('prior','fixed','candidate')
files=[p/f'egl-cp068-{mode}-view-{i}.png' for i in range(1,4)]+[p/f'egl-cp068-{mode}-report.json'];assert all(x.is_file() for x in files)
r=json.load(open(files[-1]));assert len(r['actualRenders'])==3 and all(x['glError']==0 for x in r['actualRenders'])
def sha(q):return hashlib.file_digest(q.open('rb'),'sha256').hexdigest()
m={'scope':'Actual fictional native scenic view, dated source, not browser/current conditions or real access; prior and fixed use same absolute eye; candidate is reanchored.' ,'mode':mode,'files':[dict(path=str(x),bytes=x.stat().st_size,sha256=sha(x)) for x in files]}
q=p/f'cp068-{mode}-proof-manifest.json';q.write_text(json.dumps(m,indent=2))
a=p/f'Everest-CP068-{mode}-actual-proof.tar.gz'
with tarfile.open(a,'w:gz',compresslevel=1) as t:
 for f in files+[q]:t.add(f,arcname=str(f),recursive=False)
with tarfile.open(a,'r:gz') as t:
 for x in m['files']:assert hashlib.file_digest(t.extractfile(x['path']),'sha256').hexdigest()==x['sha256']
print(json.dumps(dict(mode=mode,bytes=a.stat().st_size,sha256=sha(a),md5=hashlib.file_digest(a.open('rb'),'md5').hexdigest())))
