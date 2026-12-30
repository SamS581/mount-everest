#!/usr/bin/env python3
"""Optional four-pass native quality preview. Not browser/runtime control.
Default = four verified high-model frozen poses; --all-high permits
the other predeclared CP040 highest-model compass views. --reuse requires
existing compatible native per-sample reports, no claimed extra render.
"""
from pathlib import Path
import json,hashlib,subprocess,sys,os
import numpy as np
from PIL import Image
p=Path(__file__).parent;d=p/'data';all_high='--all-high' in sys.argv;reuse='--reuse' in sys.argv
n=10 if all_high else 4
native=json.load(open(d/'cp041-far-mesh-report.json'))['variants'][1]['mesh_hashes']
for k,h in native.items():
 assert hashlib.sha256((p/f'cp041-curved-{k}.bin').read_bytes()).hexdigest()==h
if not reuse:
 subprocess.run([sys.executable,str(p/'build_cp042_jitter_templates.py')],check=True,cwd=p)
 for i in range(4):
  args=[sys.executable,str(p/'render_cp042_qa.py'),f'jitter-{i}']
  if all_high:args.append('--all-high')
  subprocess.run(args,check=True,cwd=p,env={**os.environ,'LP_NUM_THREADS':'2','OPENBLAS_NUM_THREADS':'1'})
for i in range(4):
 rep=json.load(open(p/f'egl-cp042-jitter-{i}-report.json'))
 assert len(rep['actualRenders'])==n and all(q['glError']==0 and q['width']==800 and q['height']==450 for q in rep['actualRenders'])
def lin(x):x=x/255.;return np.where(x<=.04045,x/12.92,((x+.055)/1.055)**2.4)
def srgb(x):return np.clip(np.where(x<=.0031308,x*12.92,1.055*x**(1/2.4)-.055),0,1)
rep=[]
for i in range(1,n+1):
 sources=[p/f'egl-cp042-jitter-{k}-view-{i}.png' for k in range(4)]
 a=np.mean([lin(np.asarray(Image.open(f),dtype=np.float32)) for f in sources],axis=0)
 out=p/f'cp042-quality-preview-view-{i}.png';Image.fromarray(np.round(srgb(a)*255).astype(np.uint8)).save(out)
 rep.append({'view':i,'sample_hashes':[hashlib.sha256(q.read_bytes()).hexdigest() for q in sources],'output_sha256':hashlib.sha256(out.read_bytes()).hexdigest()})
(d/'cp042-quality-preview-report.json').write_text(json.dumps({'scope':'Native four-pass quality preview, no browser runtime or empirical photographic truth. Original geometry/materials/light/air retained; sample-average after tone-mapped framebuffer in presumed display-linear light.','pose_set':'ten highest-model virtual panorama poses' if all_high else 'four independently validated frozen camera pairs','actual_preview_frames':rep,'reused_samples':reuse},indent=2)+'\n')
print('Four-pass quality preview:',n,'frames')
