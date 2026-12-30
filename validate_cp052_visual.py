#!/usr/bin/env python3
"""Actual native pair and unchanged lower/general controls; not photo truth."""
from pathlib import Path
import hashlib,json,zipfile
from PIL import Image,ImageDraw
import numpy as np
p=Path(__file__).parent
prior=json.loads((p/'data/cp051-visual-validation.json').read_text())
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
pairs=[]
for r in prior['actual_matched_pairs']:
 a=p/r['candidate'];b=p/r['candidate'].replace('cp051','cp052');assert sha(a)==r['sha256'][1]
 A=np.asarray(Image.open(a).convert('RGB'),dtype=np.int16);B=np.asarray(Image.open(b).convert('RGB'),dtype=np.int16);D=np.abs(A-B)
 pairs.append(dict(before=a.name,after=b.name,before_sha256=sha(a),after_sha256=sha(b),mean_abs_channel_255=float(D.mean()),fraction_any_channel_over_2=float((D.max(2)>2).mean()),fraction_any_channel_over_16=float((D.max(2)>16).mean()),max_change=int(D.max())))
siblings=[]
for r in prior['actual_older_sibling_checks']:
 s=p/r['candidate'].replace('cp051','cp052');siblings.append(dict(actual=s.name,prior_hash=r['sha256'][1],actual_hash=sha(s),pixel_file_exact=sha(s)==r['sha256'][1]))
files=[p/r['after'] for r in pairs];archives=[]
for i in range(0,len(files),3):
 z=p/f'data/cp052-actual-raw-{i//3+1:02d}.zip'
 with zipfile.ZipFile(z,'w',compression=zipfile.ZIP_STORED) as Z:
  for f in files[i:i+3]:Z.write(f,f.name)
 with zipfile.ZipFile(z) as Z:
  assert Z.testzip() is None
  for f in files[i:i+3]:assert hashlib.sha256(Z.read(f.name)).hexdigest()==sha(f)
 archives.append(dict(path=str(z.relative_to(p)),sha256=sha(z),bytes=z.stat().st_size,files=[f.name for f in files[i:i+3]]))
out=p/'proof';out.mkdir(exist_ok=True)
for label,views in [('cardinal',[1,3,5,7]),('translated',[9,10,11,12])]:
 im=Image.new('RGB',(1600,475*len(views)),(12,16,20));d=ImageDraw.Draw(im)
 for j,i in enumerate(views):
  for k,v in enumerate(['051','052']):
   im.paste(Image.open(p/f'egl-cp{v}-candidate-view-{i}.png'),(k*800,j*475+25));d.text((k*800+8,j*475+5),f'CP{v} actual same-camera {label} {i}',fill='white')
 im.save(out/f'CP052-{label}-actual-review.jpg',quality=90)
r=dict(scope='Actual native EGL visual regression on exact CP051 geometry, generic sunlight. No photo ground truth, no weather/current/real access claim.',selected=False,actual_matched_pairs=pairs,actual_older_sibling_checks=siblings,siblings_exact=sum(x['pixel_file_exact'] for x in siblings),raw_archives=archives,browser_verified=False)
(p/'data/cp052-visual-validation.json').write_text(json.dumps(r,indent=2))
print(json.dumps({**r,'actual_matched_pairs':[(v['mean_abs_channel_255'],v['fraction_any_channel_over_2']) for v in pairs]},indent=2))
