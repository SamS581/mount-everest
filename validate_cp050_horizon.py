#!/usr/bin/env python3
from pathlib import Path
from PIL import Image,ImageDraw
import numpy as np,hashlib,json,zipfile
p=Path(__file__).parent;d=p/'data';proof=p/'proof'
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def comp(a,b):
 pa,pb=p/a,p/b;A=np.asarray(Image.open(pa)).astype(float);B=np.asarray(Image.open(pb)).astype(float);assert A.shape==B.shape
 return {'previous':a,'candidate':b,'sha256':[sha(pa),sha(pb)],'exact':sha(pa)==sha(pb),'mean_abs_channel_255':float(np.abs(A-B).mean())}
pairs=[comp(f'egl-cp049-candidate-view-{i}.png',f'egl-cp050-candidate-view-{i}.png') for i in range(1,12)]
siblings=[comp(f'egl-cp049-candidate-{k}-view-{i}.png',f'egl-cp050-{k}-view-{i}.png') for k,n in [('siblings',4),('lower',6)] for i in range(1,n+1)]
assert all(v['exact'] for v in siblings)
raws=[p/v['candidate'] for v in pairs]+[p/f'egl-cp050-mask-view-{i}.png' for i in range(1,12)]
archives=[];cur=[];n=0
def pack(fs):
 f=d/f'cp050-actual-sky-raw-{len(archives)+1:02}.zip'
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
for k,i in enumerate([1,5,9,10]):
 F=[f'egl-cp049-candidate-view-{i}.png',f'egl-cp050-candidate-view-{i}.png',f'cp050-horizon-band-view-{i}.png']
 for j,f in enumerate(F):
  a=Image.open(p/f).convert('RGB').resize((500,281),Image.Resampling.LANCZOS);I.paste(a,(500*j,305*k+24));dr.text((500*j+8,305*k+5),f'{["CP049 prior sky","CP050 angular remap","Actual sky mask • amber band • magenta unknown"][j]} - view {i}',fill='white')
I.save(proof/'CP050-sky-band-causal-proof.jpg',quality=92)
old=json.load(open(d/'cp049-landform-mesh-report.json'))['mesh_hashes'];current={k:sha(p/f'cp049-landform-{k}.bin') for k in ['vb','idx','color']};assert old==current
# Verify final precision branch retains all initial high panoramas byte exact.
initial={}
for l in (p/'cp050-high-original-hashes.txt').read_text().splitlines():
 sha0,f=l.split();initial[f]=sha0;assert sha(p/f)==sha0
r={'scope':'Optional high-model generic sky angular presentation, geometry and original solar irradiance unchanged. No current weather/real conditions/access/photo accuracy/browser verification.','actual_high_matched':pairs,'actual_lower_siblings':siblings,'previous_exact_geometry':current,'final_vs_initial_high_actual_exact':initial,'raw_archives':archives,'browser_verified':False}
(d/'cp050-visual-validation.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps({'actual_difference':[v['mean_abs_channel_255'] for v in pairs],'siblings_exact':len(siblings),'archives':[a['path'] for a in archives]},indent=2))
