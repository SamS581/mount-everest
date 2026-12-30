#!/usr/bin/env python3
from pathlib import Path
from PIL import Image,ImageDraw
import numpy as np,hashlib,json,zipfile
p=Path(__file__).parent;d=p/'data';proof=p/'proof'
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def comp(a,b):
 pa,pb=p/a,p/b;A=np.asarray(Image.open(pa)).astype(float);B=np.asarray(Image.open(pb)).astype(float);assert A.shape==B.shape
 return {'previous':a,'candidate':b,'sha256':[sha(pa),sha(pb)],'exact':sha(pa)==sha(pb),'mean_abs_channel_255':float(np.abs(A-B).mean())}
pairs={k:[comp(f'egl-cp045-harmonic-reanchored-view-{i}.png',f'egl-cp046-{k}-view-{i}.png') for i in range(1,5)] for k in ['fixed','reanchored']}
detail=[comp(f'egl-cp046-detail-base-view-{i}.png',f'egl-cp046-detail-fixed-view-{i}.png') for i in range(1,3)]
siblings=[comp(f'egl-cp045-harmonic-{k}-view-{i}.png',f'egl-cp046-{k}-view-{i}.png') for k,n in [('siblings',4),('peak-siblings',10)] for i in range(1,n+1)]
assert all(v['exact'] for v in siblings)
raws=[p/v['candidate'] for a in pairs.values() for v in a]+[p/v[k] for v in detail for k in ['previous','candidate']]
archives=[];cur=[];n=0
def pack(fs):
 f=d/f'cp046-diagnostic-raw-{len(archives)+1:02}.zip'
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
 F=[f'egl-cp045-harmonic-reanchored-view-{i}.png',f'egl-cp046-fixed-view-{i}.png',f'egl-cp046-reanchored-view-{i}.png']
 for j,f in enumerate(F):
  a=Image.open(p/f).convert('RGB').resize((500,281),Image.Resampling.LANCZOS);I.paste(a,(500*j,305*(i-1)+24));dr.text((500*j+8,305*(i-1)+5),f'{["CP045 previous", "CP046 same absolute eye", "CP046 corrected modeled eye"][j]} - view {i}',fill='white')
I.save(proof/'CP046-scan-all-wide-views.jpg',quality=90)
old=json.load(open(d/'cp045-harmonic-mesh-report.json'))['mesh_hashes'];current={k:sha(p/f'cp045-harmonic-{k}.bin') for k in ['vb','idx','color']};assert old==current
r={'scope':'Rejected geometry-only generic skin trial. Actual exact camera and separate reanchored model eyes. Differences not photo accuracy. Repetitive grazing-angle artifacts and modest realistic gain not worth added geometry, retain prior CP045.','actual_paired_prior_fixed_or_reanchored':pairs,'actual_close_same_absolute_eye':detail,'siblings':siblings,'siblings_exact':sum(x['exact'] for x in siblings),'unchanged_previous_geometry':current,'raw_archives':archives,'selected':False,'browser_verified':False}
(d/'cp046-diagnostic-validation.json').write_text(json.dumps(r,indent=2)+'\n')
print(json.dumps({'wide':[v['mean_abs_channel_255'] for v in pairs['fixed']],'detail':[v['mean_abs_channel_255'] for v in detail],'archives':[a['path'] for a in archives]},indent=2))
