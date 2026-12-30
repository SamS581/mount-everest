#!/usr/bin/env python3
"""Pack verified immutable model stage, no renderer, no Drive transfer."""
from pathlib import Path
import sys,hashlib,tarfile,json
p=Path(__file__).parent
stage=sys.argv[1]; assert stage in ('cp034-pleiades','cp037-snow','cp038-mixed','cp045-harmonic','cp051-multisector')
stage_report={'cp034-pleiades':'cp034-mesh-report.json','cp037-snow':'cp037-snow-skin-report.json','cp038-mixed':'cp038-mixed-surface-report.json','cp045-harmonic':'cp045-harmonic-mesh-report.json','cp051-multisector':'cp051-multisector-mesh-report.json'}[stage]
expected=json.load(open(p/'expected-mesh'/stage_report)); hashes=expected.get('mesh_hashes',expected.get('hashes')); assert hashes
def digest(path,algo='sha256'):
 with path.open('rb') as f:return hashlib.file_digest(f,algo).hexdigest()
files=[stage+'-'+k+'.bin' for k in ('vb','idx','color')]
assert all(digest(p/f)==hashes[k] for f,k in zip(files,('vb','idx','color')))
files+=['egl-camera.json','shadow-raster.bin','lod-test-report.json','data/'+stage_report,'expected-mesh/'+stage_report]
for f in sorted((p/'data').glob('cp064-mesh-restore-phase-*.json')):files.append(str(f.relative_to(p)))
manifest=dict(stage=stage,prior_expected_mesh=hashes,scope='Lossless restart cache; public rights-cleared reconstruction derivatives only; not present conditions or browser runtime.',entries=[dict(path=f,bytes=(p/f).stat().st_size,sha256=digest(p/f)) for f in files])
mp=p/'cp064-restart-manifest.json';mp.write_text(json.dumps(manifest,indent=2)+'\n')
out=p/('Everest-CP064-'+stage+'-restart.tar.gz')
with tarfile.open(out,'w:gz',compresslevel=2) as tar:
 for f in files+['cp064-restart-manifest.json']:
  tar.add(p/f,arcname=f,recursive=False)
with tarfile.open(out,'r:gz') as tar:
 for x in manifest['entries']:
  with tar.extractfile(x['path']) as f:assert hashlib.file_digest(f,'sha256').hexdigest()==x['sha256']
result=dict(path=str(out),bytes=out.stat().st_size,sha256=digest(out),md5=digest(out,'md5'),verified_entries=len(files),stage=stage)
(p/'data'/('cp064-'+stage+'-restart-local-verification.json')).write_text(json.dumps(result,indent=2))
print(json.dumps(result),flush=True)
