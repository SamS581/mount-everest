#!/usr/bin/env python3
from pathlib import Path
from PIL import Image,ImageDraw
import numpy as np,hashlib,json,zipfile
p=Path(__file__).parent;d=p/'data';proof=p/'proof'
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def comp(a,b):
 pa,pb=p/a,p/b;A=np.asarray(Image.open(pa)).astype(float);B=np.asarray(Image.open(pb)).astype(float);assert A.shape==B.shape
 return {'previous':a,'candidate':b,'sha256':[sha(pa),sha(pb)],'exact':sha(pa)==sha(pb),'mean_abs_channel_255':float(np.abs(A-B).mean())}
pairs=[comp(f'egl-cp047-baseline-view-{i}.png',f'egl-cp047-candidate-view-{i}.png') for i in range(1,7)]
old=[comp(f'egl-cp045-harmonic-reanchored-view-{i}.png',f'egl-cp047-baseline-view-{i}.png') for i in range(1,5)]
siblings=[comp(f'egl-cp045-harmonic-{k}-view-{i}.png',f'egl-cp047-candidate-{k}-view-{i}.png') for k,n in [('siblings',4),('peak-siblings',10)] for i in range(1,n+1)]
assert all(x['exact'] for x in old+siblings+pairs[:3])
raws=[p/v['candidate'] for v in pairs[3:]]+[p/v['previous'] for v in pairs[4:]]+[p/f'egl-cp047-candidate-world-{a}-view-1.png' for a in ['x','y','z']]
archives=[];cur=[];n=0
def pack(fs):
 f=d/f'cp047-candidate-actual-raw-{len(archives)+1:02}.zip'
 with zipfile.ZipFile(f,'w',compression=zipfile.ZIP_STORED) as z:
  for a in fs:z.write(a,a.name)
 with zipfile.ZipFile(f) as z:
  assert z.testzip() is None
  for a in fs:assert hashlib.sha256(z.read(a.name)).hexdigest()==sha(a)
 archives.append({'path':f.name,'sha256':sha(f),'files':[a.name for a in fs]})
for f in raws:
 if n+f.stat().st_size>1600000 and cur:pack(cur);cur=[];n=0
 cur.append(f);n+=f.stat().st_size
if cur:pack(cur)
I=Image.new('RGB',(1200,3*361));dr=ImageDraw.Draw(I)
for k,v in enumerate(pairs[3:]):
 for j,f in enumerate([v['previous'],v['candidate']]):
  a=Image.open(p/f).convert('RGB').resize((600,337),Image.Resampling.LANCZOS);I.paste(a,(600*j,361*k+24));dr.text((600*j+8,361*k+5),f'{["CP045 previous","CP047 dated native turned landform"][j]} - view {k+4}',fill='white')
I.save(proof/'CP047-all-turned-views.jpg',quality=92)
oldhash=json.load(open(d/'cp045-harmonic-mesh-report.json'))['mesh_hashes'];current={k:sha(p/f'cp045-harmonic-{k}.bin') for k in ['vb','idx','color']};assert oldhash==current
r={'scope':'Actual native same pose source-defined turned extension. No photo accuracy, current, access or browser claim.','actual_paired_views':pairs,'actual_prior_baseline_reproducibility':old,'actual_unrelated_sibling_checks':siblings,'unchanged_previous_geometry':current,'raw_archives':archives,'browser_verified':False}
(d/'cp047-visual-validation.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps({'actual_pairs':[v['mean_abs_channel_255'] for v in pairs],'siblings_exact':len(siblings),'archives':[a['path'] for a in archives]},indent=2))
