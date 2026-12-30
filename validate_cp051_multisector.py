#!/usr/bin/env python3
from pathlib import Path
from PIL import Image,ImageDraw
import numpy as np,hashlib,json,zipfile
p=Path(__file__).parent;d=p/'data';proof=p/'proof'
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def comp(a,b):
 pa,pb=p/a,p/b;A=np.asarray(Image.open(pa)).astype(float);B=np.asarray(Image.open(pb)).astype(float);assert A.shape==B.shape
 return {'previous':a,'candidate':b,'sha256':[sha(pa),sha(pb)],'exact':sha(pa)==sha(pb),'mean_abs_channel_255':float(np.abs(A-B).mean())}
pairs=[comp(f'egl-cp050-candidate-view-{i}.png' if i<=11 else 'egl-cp051-baseline-east-view-1.png',f'egl-cp051-candidate-view-{i}.png') for i in range(1,13)]
siblings=[comp(f'egl-cp050-{k}-view-{i}.png',f'egl-cp051-{k}-view-{i}.png') for k,n in [('siblings',4),('lower',6)] for i in range(1,n+1)]
assert all(x['exact'] for x in siblings[4:])
raws=[p/v['candidate'] for v in pairs if not v['exact']]+[p/pairs[-1]['previous']]+[p/v['candidate'] for v in siblings if not v['exact']]+[p/f'egl-cp051-candidate-world-{a}-view-{i}.png' for a in ['x','y','z'] for i in [1,2,3]]
archives=[];cur=[];n=0
def pack(fs):
 f=d/f'cp051-candidate-actual-raw-{len(archives)+1:02}.zip'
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
# All 12 actual full panorama scenes, both old and selected. Small montage
# only; raw paired actual imagery retained separately.
for k,indices in [('cardinal',[1,3,5,7]),('diagonal',[2,4,6,8]),('translated',[9,10,11,12])]:
 I=Image.new('RGB',(1200,4*361));dr=ImageDraw.Draw(I)
 for row,i in enumerate(indices):
  v=pairs[i-1]
  for j,f in enumerate([v['previous'],v['candidate']]):
   a=Image.open(p/f).convert('RGB').resize((600,337),Image.Resampling.LANCZOS);I.paste(a,(600*j,361*row+24));dr.text((600*j+8,361*row+5),f'{["CP050 prior","CP051 source-defined landforms"][j]} - high model view {i}',fill='white')
 I.save(proof/f'CP051-{k}-all-views.jpg',quality=92)
old=json.load(open(d/'cp049-landform-mesh-report.json'))['mesh_hashes'];current={k:sha(p/f'cp049-landform-{k}.bin') for k in ['vb','idx','color']};assert old==current
r={'scope':'Optional dated coherent three-region panorama actual same-pose comparisons. Some older general views see changed landforms; original versions exact separately. Not survey/photo accuracy/current conditions or real access.','actual_matched_pairs':pairs,'actual_older_sibling_checks':siblings,'siblings_exact':sum(x['exact'] for x in siblings),'unchanged_prior_geometry':current,'raw_archives':archives,'browser_verified':False}
(d/'cp051-visual-validation.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps({'actual_pairs':[v['mean_abs_channel_255'] for v in pairs],'siblings_exact':r['siblings_exact'],'archives':[a['path'] for a in archives]},indent=2))
