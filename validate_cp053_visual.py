#!/usr/bin/env python3
"""Actual contrast-only comparisons, same geometry, independent source class
audit; direction agreement verifies applied prior, not photo accuracy."""
from pathlib import Path
import hashlib,json,zipfile
import numpy as np
from PIL import Image,ImageDraw
from scipy.ndimage import map_coordinates
p=Path(__file__).parent;d=p/'data';old=json.loads((d/'cp051-visual-validation.json').read_text())
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
pairs=[]
for r in old['actual_matched_pairs']:
 a=p/r['candidate'];b=p/r['candidate'].replace('cp051-candidate','cp053-contrast');assert sha(a)==r['sha256'][1]
 A=np.asarray(Image.open(a).convert('RGB'),dtype=np.int16);B=np.asarray(Image.open(b).convert('RGB'),dtype=np.int16);D=np.abs(A-B)
 pairs.append(dict(before=a.name,after=b.name,before_sha256=sha(a),after_sha256=sha(b),mean_abs_channel_255=float(D.mean()),fraction_any_channel_over_5=float((D.max(2)>5).mean()),max_channel_change=int(D.max())))
atlas=np.asarray(Image.open(d/'cp053-high-source-atlas.png').convert('RGBA'),dtype=np.float32)/255;N=atlas.shape[0];L=160*33.74669813433422
views=json.loads((d/'cp040-peak-native-views.json').read_text())['highest_views'];scope=[]
for i,v in enumerate([1,3,5],1):
 coords=[]
 for ax in 'xyz':
  A=np.asarray(Image.open(p/f'egl-cp051-candidate-world-{ax}-view-{i}.png')).astype(np.int32);coords.append(((A[:,:,0]<<16)|(A[:,:,1]<<8)|A[:,:,2])/16-200000)
 Q=np.stack(coords,axis=-1);E=views[v-1];dist=np.linalg.norm(Q-np.array([E['x'],E['eye'],E['z']]),axis=-1)
 terrain=Q[:,:,1]>-1500;inside=terrain&(abs(Q[:,:,0])<L)&(abs(Q[:,:,2])<L)
 X=(Q[:,:,0]+L)/(2*L)*N-.5;Z=(Q[:,:,2]+L)/(2*L)*N-.5
 c=map_coordinates(atlas[:,:,1],[Z,X],order=1,mode='nearest');f=map_coordinates(atlas[:,:,0],[Z,X],order=1,mode='nearest')*1.55-.9
 strong=inside&(abs(Q[:,:,0])<.91*L)&(abs(Q[:,:,2])<.91*L)&(dist>350)&(c>.35)&(abs(f)>.10)
 A=np.asarray(Image.open(p/f'egl-cp051-candidate-view-{v}.png').convert('RGB'),dtype=float);B=np.asarray(Image.open(p/f'egl-cp053-contrast-view-{v}.png').convert('RGB'),dtype=float);delta=(B-A);lum=delta@[.2126,.7152,.0722]
 scope.append(dict(view=v,strong_detail_actual_hits=int(strong.sum()),within_strong_mean_change=float(abs(delta[strong]).mean()),predicted_sign_agreement=float((np.sign(lum[strong])==np.sign(f[strong])).mean()),outside_crop_changed_pixels=int(np.any(delta[~inside]!=0,axis=1).sum()),actual_sky_changed_pixels=int(np.any(delta[~terrain]!=0,axis=1).sum())))
siblings=[]
for r in old['actual_older_sibling_checks']:
 q=p/r['candidate'].replace('cp051','cp053')
 if q.exists():siblings.append(dict(actual=q.name,prior_hash=r['sha256'][1],actual_hash=sha(q),pixel_file_exact=sha(q)==r['sha256'][1]))
files=[p/r['after'] for r in pairs]+[p/f'egl-cp053-mask-base-view-{i}.png' for i in [1,2,3]]
archives=[]
for i in range(0,len(files),3):
 z=d/f'cp053-actual-raw-{i//3+1:02d}.zip'
 with zipfile.ZipFile(z,'w',compression=zipfile.ZIP_STORED) as Z:
  for f in files[i:i+3]:Z.write(f,f.name)
 with zipfile.ZipFile(z) as Z:
  assert Z.testzip() is None
  for f in files[i:i+3]:assert hashlib.sha256(Z.read(f.name)).hexdigest()==sha(f)
 archives.append(dict(path=str(z.relative_to(p)),sha256=sha(z),bytes=z.stat().st_size,files=[f.name for f in files[i:i+3]]))
for label,indices in [('cardinal',[1,3,5,7]),('translated',[9,10,11,12])]:
 im=Image.new('RGB',(1600,475*len(indices)),(12,16,20));draw=ImageDraw.Draw(im)
 for j,v in enumerate(indices):
  for k,cp in enumerate(['051-candidate','053-contrast']):
   im.paste(Image.open(p/f'egl-cp{cp}-view-{v}.png'),(k*800,j*475+25));draw.text((k*800+8,j*475+5),f'CP{cp[:3]} actual {label} view {v}',fill='white')
 im.save(p/'proof'/f'CP053-{label}-actual-comparison.jpg',quality=90)
r=dict(scope='Actual matched native EGL optional material appearance trial on exact CP051 geometry/light/sky. Separately dated optical data not intrinsic measured albedo, current condition, photographic metric, access or route.',actual_matched=pairs,source_visible_scope=scope,siblings=siblings,siblings_exact=sum(x['pixel_file_exact'] for x in siblings),raw_archives=archives,browser_verified=False)
(d/'cp053-visual-validation.json').write_text(json.dumps(r,indent=2));print(json.dumps(dict(matched=[(x['mean_abs_channel_255'],x['fraction_any_channel_over_5']) for x in pairs],scope=scope,siblings=siblings),indent=2))
