#!/usr/bin/env python3
from pathlib import Path
from PIL import Image,ImageDraw
import numpy as np,hashlib,json,zipfile
p=Path(__file__).parent;d=p/'data';proof=p/'proof'
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def comp(a,b):
 pa,pb=p/a,p/b;A=np.asarray(Image.open(pa)).astype(float);B=np.asarray(Image.open(pb)).astype(float);assert A.shape==B.shape
 return {'previous':a,'candidate':b,'sha256':[sha(pa),sha(pb)],'exact':sha(pa)==sha(pb),'mean_abs_channel_255':float(np.abs(A-B).mean())}
pairs=[]
for i in range(1,5):
 a,b=f'egl-cp043-candidate-view-{i}.png',f'egl-cp044-debris-view-{i}.png';f=p/f'egl-cp044-mask-view-{i}.png'
 A=np.asarray(Image.open(p/a)).astype(float);B=np.asarray(Image.open(p/b)).astype(float);M=np.asarray(Image.open(f))[:,:,:3];assert np.isin(M,[0,255]).all();M=M[:,:,0]>127;C=np.abs(A-B)
 pairs.append(dict(comp(a,b),mask=f.name,mask_sha256=sha(f),visible_mask_pixels=int(M.sum()),visible_mask_fraction=float(M.mean()),inside_mask_mean_abs_channel=float(C[M].mean()),outside_mask_mean_abs_channel=float(C[~M].mean())))
siblings=[comp(f'egl-cp043-candidate-{k}-view-{i}.png',f'egl-cp044-debris-{k}-view-{i}.png') for k,n in [('siblings',4),('peak-siblings',10)] for i in range(1,n+1)]
assert max(v['mean_abs_channel_255'] for v in siblings)<.1
assert all(x['outside_mask_mean_abs_channel']<1. for x in pairs)
raws=[p/v[k] for v in pairs for k in ['candidate','mask']]+[p/v['candidate'] for v in siblings if not v['exact']]
archives=[];cur=[];n=0
def pack(fs):
 f=d/f'cp044-actual-raw-{len(archives)+1:02}.zip'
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
I=Image.new('RGB',(1500,4*305));draw=ImageDraw.Draw(I)
for i,v in enumerate(pairs):
 for j,k in enumerate(['previous','candidate','mask']):
  a=Image.open(p/v[k]).convert('RGB').resize((500,281),Image.Resampling.LANCZOS);I.paste(a,(500*j,305*i+24));draw.text((500*j+8,305*i+5),f'{["CP043 prior", "CP044 historical debris", "Actual source effect mask"][j]} - view {i+1}',fill='white')
I.save(proof/'CP044-native-debris-all-views.jpg',quality=91)
old=json.load(open(d/'cp043-mesh-report.json'))['mesh_hashes'];current={k:sha(p/f'cp043-glacier-{k}.bin') for k in ['vb','idx','color']};assert old==current
r={'scope':'Actual paired native EGL same geometry and lights; change magnitude is not photographic accuracy. Binary actual depth-tested historical class weight >0.5, not independently surveyed debris pixels.','actual_matched_pairs':pairs,'siblings':siblings,'siblings_exact':sum(x['exact'] for x in siblings),'unchanged_base_geometry':current,'raw_archives':archives,'browser_verified':False}
(d/'cp044-visual-validation.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2))
