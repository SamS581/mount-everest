#!/usr/bin/env python3
"""Bounded CC0 generic Poly Haven rock model source acquisition."""
import json,hashlib,subprocess
from pathlib import Path
from urllib.request import urlopen
from concurrent.futures import ThreadPoolExecutor
root=Path(__file__).parent;d=root/'data';cache=d/'rock-scan-cache';cache.mkdir(exist_ok=True)
ids=['rock_07','rock_09','stone_01'];out={'license':'CC0 1.0 Universal','license_reference':'https://polyhaven.com/license','scope':'Generic real scanned models; source assets not from Everest; positions, scale and lithic composition inferred.'}
tasks=[]
for k in ids:
 for tag in ('info','files'):
  f=root/f'cp019-{k}-{tag}.json'
  if not f.exists():f.write_bytes(urlopen(f'https://api.polyhaven.com/{tag}/{k}',timeout=20).read())
 info=json.loads((root/f'cp019-{k}-info.json').read_text());data=json.loads((root/f'cp019-{k}-files.json').read_text())['gltf']['1k']['gltf']
 folder=cache/k;folder.mkdir(exist_ok=True)
 out[k]={'source':f'https://polyhaven.com/a/{k}','authors':info['authors'],'source_dimensions_metadata':info['dimensions'],'source_published_polycount':info['polycount'],'files':{}}
 selected={Path(data['url']).name:data}
 selected.update({n:f for n,f in data['include'].items() if n.endswith('.bin') or '_diff_' in n or '_arm_' in n})
 for n,f in selected.items():
  p=folder/n;p.parent.mkdir(exist_ok=True,parents=True);tasks.append((k,p,f))
def get(q):
 k,p,f=q;assert f['size']<2_000_000
 if not p.exists() or hashlib.md5(p.read_bytes()).hexdigest()!=f['md5']:
  subprocess.run(['curl','-fsSL','--connect-timeout','20','--max-time','40','--retry','1','--retry-delay','1',f['url'],'-o',str(p)],check=True)
 b=p.read_bytes();assert len(b)==f['size'] and hashlib.md5(b).hexdigest()==f['md5']
 return k,p,{'url':f['url'],'bytes':len(b),'publisher_md5':f['md5'],'sha256':hashlib.sha256(b).hexdigest()}
with ThreadPoolExecutor(max_workers=2) as pool:
 for k,p,report in pool.map(get,tasks):
  out[k]['files'][str(p.relative_to(cache/k))]=report;print(k,p.name,report['bytes'],flush=True)
  (d/'cp019-rock-scan-acquisition.json').write_text(json.dumps(out,indent=2)+'\n')
