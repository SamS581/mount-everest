#!/usr/bin/env python3
from pathlib import Path
from PIL import Image,ImageDraw
import numpy as np,hashlib,json,zipfile
p=Path(__file__).parent;d=p/'data';proof=p/'proof'
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def comp(a,b):
 pa,pb=p/a,p/b;A=np.asarray(Image.open(pa)).astype(float);B=np.asarray(Image.open(pb)).astype(float);assert A.shape==B.shape
 return {'previous':a,'candidate':b,'sha256':[sha(pa),sha(pb)],'exact':sha(pa)==sha(pb),'mean_abs_channel_255':float(np.abs(A-B).mean())}
pairs=[comp(f'egl-cp047-candidate-view-{i}.png',f'egl-cp048-candidate-view-{i}.png') for i in range(1,7)]
masks=[comp(f'egl-cp048-snow-base-view-{i}.png',f'egl-cp048-snow-candidate-view-{i}.png') for i in range(1,5)]
siblings=[comp(f'egl-cp047-candidate-{k}-view-{i}.png',f'egl-cp048-{k}-view-{i}.png') for k,n in [('siblings',4),('peak-siblings',10)] for i in range(1,n+1)]
raws=[p/v['candidate'] for v in pairs]+[p/v[k] for v in masks for k in ['previous','candidate']]+[p/v['candidate'] for v in siblings if not v['exact']]
archives=[];cur=[];n=0
def pack(fs):
 f=d/f'cp048-diagnostic-raw-{len(archives)+1:02}.zip'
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
I=Image.new('RGB',(1500,4*305));dr=ImageDraw.Draw(I)
for i in range(1,5):
 F=[f'egl-cp048-snow-base-view-{i}.png',f'egl-cp048-snow-candidate-view-{i}.png',f'egl-cp048-candidate-view-{i}.png']
 for j,f in enumerate(F):
  a=Image.open(p/f).convert('RGB').resize((500,281),Image.Resampling.LANCZOS);I.paste(a,(500*j,305*(i-1)+24));dr.text((500*j+8,305*(i-1)+5),f'{["Actual prior snow shader","Actual candidate snow shader","Actual candidate material"][j]} - view {i}',fill='white')
I.save(proof/'CP048-optical-material-masks.jpg',quality=92)
old=json.load(open(d/'cp047-turned-mesh-report.json'))['mesh_hashes'];current={k:sha(p/f'cp047-turned-{k}.bin') for k in ['vb','idx','color']};assert old==current
r={'scope':'Rejected dated class/contrast material diagnostic, exact previous CP047 terrain/scene retained. Actual contextual material class comparison not photo accuracy.','actual_paired_views':pairs,'actual_material_fraction_masks':masks,'actual_prior_sibling_matched':siblings,'previous_exact_geometry':current,'siblings_exact':sum(v['exact'] for v in siblings),'raw_archives':archives,'selected':False,'browser_verified':False}
(d/'cp048-diagnostic-visual-validation.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps({'difference':[x['mean_abs_channel_255'] for x in pairs],'siblings_exact':r['siblings_exact'],'archives':[a['path'] for a in archives]},indent=2))
