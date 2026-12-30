#!/usr/bin/env python3
from pathlib import Path
from PIL import Image,ImageDraw
import numpy as np,hashlib,json,zipfile
p=Path(__file__).parent;d=p/'data';proof=p/'proof'
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def comp(a,b):
 pa,pb=p/a,p/b;A=np.asarray(Image.open(pa)).astype(float);B=np.asarray(Image.open(pb)).astype(float);assert A.shape==B.shape
 return {'previous':a,'candidate':b,'sha256':[sha(pa),sha(pb)],'exact':sha(pa)==sha(pb),'mean_abs_channel_255':float(np.abs(A-B).mean())}
pairs={k:[comp(f'egl-cp044-debris-view-{i}.png',f'egl-cp045-harmonic-{k}-view-{i}.png') for i in range(1,5)] for k in ['fixed','reanchored']}
repair={k:[comp(f'egl-cp045-{k}-view-{i}.png',f'egl-cp045-harmonic-{k}-view-{i}.png') for i in range(1,5)] for k in ['fixed','reanchored']}
siblings=[comp(f'egl-cp044-debris-{k}-view-{i}.png',f'egl-cp045-harmonic-{k}-view-{i}.png') for k,n in [('siblings',4),('peak-siblings',10)] for i in range(1,n+1)]
assert max(v['mean_abs_channel_255'] for v in siblings)<.001
raws=[p/v['candidate'] for a in pairs.values() for v in a]+[p/v['candidate'] for v in siblings if not v['exact']]
archives=[];cur=[];n=0
def pack(fs):
 f=d/f'cp045-harmonic-raw-{len(archives)+1:02}.zip'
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
 F=[f'egl-cp044-debris-view-{i}.png',f'egl-cp045-harmonic-fixed-view-{i}.png',f'egl-cp045-harmonic-reanchored-view-{i}.png']
 for j,f in enumerate(F):
  a=Image.open(p/f).convert('RGB').resize((500,281),Image.Resampling.LANCZOS);I.paste(a,(500*j,305*(i-1)+24));dr.text((500*j+8,305*(i-1)+5),f'{["CP044 prior eye","CP045 same absolute eye (elevated)","CP045 corrected 1.65m model eye"][j]} - view {i}',fill='white')
I.save(proof/'CP045-harmonic-nearfield-all-views.jpg',quality=90)
I=Image.new('RGB',(1600,2*474));dr=ImageDraw.Draw(I)
for i,k in enumerate(['fixed','reanchored']):
 for j,f in enumerate([f'egl-cp045-{k}-view-1.png',f'egl-cp045-harmonic-{k}-view-1.png']):
  a=Image.open(p/f);I.paste(a,(800*j,474*i+24));dr.text((800*j+8,474*i+5),f'{"Initial gap-taper artifact" if j==0 else "Bounded inferred gap correction"} — {"old absolute elevated eye" if k=="fixed" else "reanchored 1.65m model eye"}',fill='white')
I.save(proof/'CP045-gap-artifact-correction.jpg',quality=92)
old=json.load(open(d/'cp043-mesh-report.json'))['mesh_hashes'];current={k:sha(p/f'cp043-glacier-{k}.bin') for k in ['vb','idx','color']};assert old==current
a=json.load(open(d/'cp045-first-gap-diagnostic.json'))['rays'];b={tuple(v['pixel']):v for v in json.load(open(d/'cp045-harmonic-gap-diagnostic.json'))['rays']}
q=[v for v in a if v['pixel'][1] in [220,245,275] and v['source_gap_clearance_proxy_m']<24 and v['model_minus_partial_supported_interpolation_proxy_m']>5]
out={'diagnostic_image_selected_artifact_rays':len(q),'no_hit_in_limited_local_triangle_subset_after_repair':sum(tuple(v['pixel']) not in b for v in q),'original_then_revised_ray_parameter_m':[[v['parameter_m'],b[tuple(v['pixel'])]['parameter_m']] for v in q if tuple(v['pixel']) in b]}
assert all(y>x for x,y in out['original_then_revised_ray_parameter_m'])
r={'scope':'Actual native same absolute eye comparison is elevated in revised geometry; reanchored model-eye comparison has different vertical position. Pixel differences not image accuracy. Inferred gap continuation separate from measured elevations.','actual_paired_prior_fixed_or_reanchored':pairs,'actual_gap_repair_pairs':repair,'siblings':siblings,'siblings_exact':sum(x['exact'] for x in siblings),'unchanged_previous_geometry':current,'artifact_ray_diagnostic':out,'raw_archives':archives,'browser_verified':False}
(d/'cp045-harmonic-visual-validation.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(out,indent=2))
