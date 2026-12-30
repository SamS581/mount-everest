#!/usr/bin/env python3
"""Actual fixed absolute vs independently corrected model eye; same prior
geometry/render evidence, not photo accuracy/survey/current/real route."""
from pathlib import Path
import hashlib,json,zipfile
from PIL import Image,ImageDraw
import numpy as np
p=Path(__file__).parent;d=p/'data';old=json.loads((d/'cp047-visual-validation.json').read_text());eye=json.loads((d/'cp054-eye-report.json').read_text())
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
pairs=[];files=[]
for i,r in enumerate(old['actual_paired_views'],1):
 a=p/r['candidate'];assert sha(a)==r['sha256'][1]
 A=np.asarray(Image.open(a).convert('RGB'),dtype=np.int16);row={'prior':a.name,'prior_sha256':sha(a),'fixed_abs_eye_over_new_terrain_m':eye['views'][i-1]['fixed_prior_eye_new_ground_clearance_m'],'reanchored_eye_vertical_shift_m':eye['views'][i-1]['vertical_eye_shift_m']}
 for mode in ['fixed','reanchored']:
  b=p/f'egl-cp054-{mode}-view-{i}.png';files.append(b);B=np.asarray(Image.open(b).convert('RGB'),dtype=np.int16);D=abs(A-B);row[mode]=dict(actual=b.name,sha256=sha(b),mean_abs_channel_255=float(D.mean()),fraction_any_channel_over_5=float((D.max(2)>5).mean()),max_change=int(D.max()))
 pairs.append(row)
siblings=[]
for r in old['actual_unrelated_sibling_checks']:
 b=p/r['candidate'].replace('cp047-candidate-','cp054-')
 if b.exists():siblings.append(dict(actual=b.name,prior_hash=r['sha256'][1],actual_hash=sha(b),pixel_file_exact=sha(b)==r['sha256'][1]))
archives=[]
for i in range(0,len(files),3):
 z=d/f'cp054-actual-raw-{i//3+1:02d}.zip'
 with zipfile.ZipFile(z,'w',compression=zipfile.ZIP_STORED) as Z:
  for f in files[i:i+3]:Z.write(f,f.name)
 with zipfile.ZipFile(z) as Z:
  assert Z.testzip() is None
  for f in files[i:i+3]:assert hashlib.sha256(Z.read(f.name)).hexdigest()==sha(f)
 archives.append(dict(path=str(z.relative_to(p)),bytes=z.stat().st_size,sha256=sha(z),files=[f.name for f in files[i:i+3]]))
for lab,ids in [('forward',[1,2,3]),('turned',[4,5,6])]:
 im=Image.new('RGB',(2400,475*len(ids)),(12,16,20));dr=ImageDraw.Draw(im)
 for j,i in enumerate(ids):
  for k,tag in enumerate(['047-candidate','054-fixed','054-reanchored']):
   im.paste(Image.open(p/f'egl-cp{tag}-view-{i}.png'),(800*k,j*475+25));dr.text((800*k+8,j*475+5),f'CP{tag} actual {lab} view {i}',fill='white')
 im.save(p/'proof'/f'CP054-{lab}-all-actuals.jpg',quality=90)
rep=dict(scope='Actual CP047 same absolute eye against candidate fixed and separately 1.65m reanchored same-horizontal virtual camera; date-specific native geometry. Not photographic accuracy/current conditions/real access or browser.',pairs=pairs,siblings=siblings,siblings_exact=sum(x['pixel_file_exact'] for x in siblings),raw_archives=archives,browser_verified=False)
(d/'cp054-visual-validation.json').write_text(json.dumps(rep,indent=2));print(json.dumps(dict(pairs=[(r['fixed']['mean_abs_channel_255'],r['reanchored']['mean_abs_channel_255']) for r in pairs],siblings=siblings,archives=archives),indent=2))
