#!/usr/bin/env python3
from pathlib import Path
from PIL import Image,ImageDraw
import numpy as np,hashlib,json,zipfile
p=Path(__file__).parent;d=p/'data';proof=p/'proof'
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def comp(a,b):
 pa,pb=p/a,p/b;A=np.asarray(Image.open(pa)).astype(float);B=np.asarray(Image.open(pb)).astype(float);assert A.shape==B.shape
 return {'previous':a,'candidate':b,'sha256':[sha(pa),sha(pb)],'exact':sha(pa)==sha(pb),'mean_abs_channel_255':float(np.abs(A-B).mean())}
pairs=[comp(f'egl-cp049-baseline-view-{i}.png',f'egl-cp049-candidate-view-{i}.png') for i in range(1,12)]
old=[comp(f'egl-cp047-candidate-peak-siblings-view-{i}.png',f'egl-cp049-baseline-view-{i}.png') for i in range(1,11)]
siblings=[comp(f'egl-cp047-candidate-siblings-view-{i}.png',f'egl-cp049-candidate-siblings-view-{i}.png') for i in range(1,5)]+[comp(f'egl-cp047-candidate-view-{i}.png',f'egl-cp049-candidate-lower-view-{i}.png') for i in range(1,7)]
assert all(v['exact'] for v in old+siblings)
raws=[p/v['candidate'] for v in pairs if not v['exact']]+[p/pairs[-1]['previous']]+[p/f'egl-cp049-candidate-world-{a}-view-1.png' for a in ['x','y','z']]
archives=[];cur=[];n=0
def pack(fs):
 f=d/f'cp049-candidate-actual-raw-{len(archives)+1:02}.zip'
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
changed=[(i,v) for i,v in enumerate(pairs,1) if not v['exact']]
I=Image.new('RGB',(1200,len(changed)*361));dr=ImageDraw.Draw(I)
for k,(i,v) in enumerate(changed):
 for j,f in enumerate([v['previous'],v['candidate']]):
  a=Image.open(p/f).convert('RGB').resize((600,337),Image.Resampling.LANCZOS);I.paste(a,(600*j,361*k+24));dr.text((600*j+8,361*k+5),f'{["CP047 previous","CP049 dated native landscape"][j]} - high model sector {i}',fill='white')
I.save(proof/'CP049-all-changed-peak-views.jpg',quality=92)
oldhash=json.load(open(d/'cp047-turned-mesh-report.json'))['mesh_hashes'];current={k:sha(p/f'cp047-turned-{k}.bin') for k in ['vb','idx','color']};assert oldhash==current
r={'scope':'Actual unchanged high-model eye panoramas and additional turned companion, same rendering materials. Not photoreal/current summit or access/route claim.','actual_matched_pairs':pairs,'actual_prior_high_baselines':old,'actual_unrelated_general_lower_sibling_checks':siblings,'unchanged_prior_geometry':current,'raw_archives':archives,'browser_verified':False}
(d/'cp049-visual-validation.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps({'actual_pairs':[v['mean_abs_channel_255'] for v in pairs],'siblings_exact':len(siblings),'archives':[a['path'] for a in archives]},indent=2))
