#!/usr/bin/env python3
"""Native material coverage experiment, no selected shader/geometry mutation."""
from pathlib import Path
import numpy as np,json,base64
root=Path(__file__).parent;d=root/'data';rng=np.random.default_rng(262)
def fract(a):return a-np.floor(a)
def h(x):
 x=fract(x*.1031);x=x+np.sum(x*(x[:,[1,0,2]]+33.33),axis=1)[:,None];return fract((x[:,0]+x[:,1])*x[:,2])
def noise(q):
 i=np.floor(q);f=fract(q);f=f*f*(3-2*f);a=np.zeros(len(i))
 for j in [0,1]:
  for k in [0,1]:
   for l in [0,1]:
    a+=h(i+[j,k,l])*(f[:,0] if j else 1-f[:,0])*(f[:,1] if k else 1-f[:,1])*(f[:,2] if l else 1-f[:,2])
 return a
# Train quantile on one random spatial sample, verify independently.
def draw(n):return noise(rng.uniform(-350,350,(n,3)))
q=np.quantile(draw(200000),np.arange(33)/32);q[0]=0;q[-1]=1
held=draw(160000);unif=np.interp(held,q,np.arange(33)/32)
fractions=np.arange(.05,1,.05);errors=[float(np.mean(unif<k)-k) for k in fractions]
# Source-only reflectance contrast from majority snow and majority bare
# regions of the existing selected two-date map (not actual albedo).
a=json.loads((d/'west-spectral-material.json').read_text())
def dec(m):return np.frombuffer(base64.b64decode(m['b64']),np.uint8).reshape(m['height'],m['width'],3)/255.
mask,src=dec(a['mask']),dec(a['tint']);rock=np.median(src[(mask[:,:,0]<.2)&(mask[:,:,2]>.6)],axis=0);snow=np.median(src[(mask[:,:,0]>.8)&(mask[:,:,2]>.6)],axis=0)
delta=snow-rock
rep={'source_model':'CP014 accepted two-date approximate incidence-normalized reflectance factor', 'rock_sample_median':rock.tolist(),'snow_sample_median':snow.tolist(),'delta':delta.tolist(),'quantiles':q.tolist(),'held_rank_samples':len(held),'max_held_coverage_bias':max(abs(np.asarray(errors))),'coverage_biases':errors,'scope':'Authored world-fixed continuous field representing unresolved physical coverage only. No individual rock/snow locations recovered, no source class changed; difference is source proxy, not measured albedo.'}
(d/'cp026-material-report.json').write_text(json.dumps(rep,indent=2)+'\n');print(json.dumps(rep,indent=2))
s=(root/'cp022-day-template.html').read_text()
i=s.index('vec3 nonPeriodicSnow')
code='float rank26(float x){float q[33]=float[33]('+','.join(f'{v:.8f}' for v in q)+'); for(int j=0;j<32;j++){if(x<=q[j+1])return (float(j)+clamp((x-q[j])/max(.00001,q[j+1]-q[j]),0.,1.))/32.;}return 1.;}\n'
s=s[:i]+code+s[i:]
needle='  float visibleShade=shade;'
effect='''
  // CP026: resolve a source-supported fractional surface as discrete material
  // coverage at an artistic physical scale. The mean linear-reflectance
  // correction is zero for a uniform rank; limit actual contrast to bounds.
  // No change to source snow classifier, nrm, true terrain or near geometry.
  float separGate=max(VistaMode,GlacierMode)*newConf*smoothstep(350.,850.,d)
    *smoothstep(.15,.57,1.-normalize(nrm).y)*(1.-kind)
    *smoothstep(.04,.18,snow)*smoothstep(.04,.18,1.-snow)
    *(1.-smoothstep(6.,19.,footprint))*(1.-historicDebris*.94);
  if(separGate>.001){
   float rank=rank26(noise3(p*vec3(.091,.052,.091)+vec3(15.7,-6.2,23.5)));
   float w=clamp(fwidth(rank)*.65,.023,.28);
   float patchSnow=smoothstep(rank-w,rank+w,snow);
   vec3 sourceDelta=vec3(DELTA);
   vec3 boundedDelta=min(sourceDelta,min(albedo/max(snow,.03),(1.-albedo)/max(1.-snow,.03)));
   albedo+=boundedDelta*(patchSnow-snow)*separGate;
  }
'''
effect=effect.replace('DELTA',','.join(f'{v:.8f}' for v in delta))
assert s.count(needle)==1;s=s.replace(needle,effect+needle)
(root/'cp026-material-template.html').write_text(s)
