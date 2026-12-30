#!/usr/bin/env python3
from pathlib import Path
from PIL import Image,ImageDraw
import numpy as np,hashlib,json,zipfile
p=Path(__file__).parent;d=p/'data';proof=p/'proof'
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def comp(a,b):
 a,b=p/a,p/b;A=np.asarray(Image.open(a)).astype(float);B=np.asarray(Image.open(b)).astype(float);assert A.shape==B.shape
 return {'previous':a.name,'candidate':b.name,'sha256':[sha(a),sha(b)],'exact':sha(a)==sha(b),'mean_abs_channel_255':float(np.abs(A-B).mean())}
pairs=[comp(f'egl-cp043-baseline-view-{i}.png',f'egl-cp043-candidate-view-{i}.png') for i in range(1,5)]
siblings=[comp(f'egl-cp041-curved-siblings-view-{i}.png',f'egl-cp043-candidate-siblings-view-{i}.png') for i in range(1,5)]+[comp(f'egl-cp041-curved-view-{i+1}.png',f'egl-cp043-candidate-peak-siblings-view-{i}.png') for i in range(1,11)]
assert max(s['mean_abs_channel_255'] for s in siblings)<.8
raws=[p/v[k] for v in pairs for k in ['previous','candidate']]+[p/v['candidate'] for v in siblings if not v['exact']]
archives=[];cur=[];n=0
def pack(fs):
 f=d/f'cp043-actual-raw-{len(archives)+1:02}.zip'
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
I=Image.new('RGB',(1200,4*361));draw=ImageDraw.Draw(I)
for i,v in enumerate(pairs):
 for j,k in enumerate(['previous','candidate']):
  a=Image.open(p/v[k]).convert('RGB').resize((600,337),Image.Resampling.LANCZOS);I.paste(a,(600*j,361*i+24));draw.text((600*j+8,361*i+5),f'{"Previous CP041" if j==0 else "Dated 8m source CP043"} • view {i+1}',fill='white')
I.save(proof/'CP043-native-glacier-all-views.jpg',quality=91)
r={'scope':'Actual identical pose render comparisons and source-dependent change, not photo accuracy. Existing CP041 portable/native options untouched; optional dated geometry only.','actual_matched_pairs':pairs,'siblings':siblings,'siblings_exact':sum(x['exact'] for x in siblings),'unchanged_source_mesh_hashes':{f:sha(p/f) for f in ['cp041-curved-vb.bin','cp041-curved-idx.bin','cp041-curved-color.bin','mesh-vb.bin','mesh-idx.bin','scan-color.bin']},'raw_archives':archives,'browser_verified':False}
(d/'cp043-visual-validation.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps({'pairs':pairs,'siblings':siblings,'archives':archives},indent=2))
