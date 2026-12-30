#!/usr/bin/env python3
"""Repeat pre-existing mountain view with +2m local virtual camera translation."""
from pathlib import Path
import numpy as np,json
p=Path(__file__).parent;c=json.load(open(p/'egl-camera.json'));prior=c['views'][2]
x,z=prior['x'],prior['z']
def terrain(x,z,v,f,C):
 box=(abs(v[:,0]-x)<60)&(abs(v[:,2]-z)<60)&(v[:,7]<.5)&(C[:,3]==0)
 faces=f[box[f].all(axis=1)]
 T=v[faces,:3];A=T[:,0,[0,2]];B=T[:,1,[0,2]];D=T[:,2,[0,2]];u=np.array([x,z])-A
 e=B-A;g=D-A;det=e[:,0]*g[:,1]-e[:,1]*g[:,0]
 ok=np.abs(det)>1e-8;a=np.zeros(len(T));b=np.zeros(len(T))
 a[ok]=(u[ok,0]*g[ok,1]-u[ok,1]*g[ok,0])/det[ok];b[ok]=(e[ok,0]*u[ok,1]-e[ok,1]*u[ok,0])/det[ok]
 q=ok&(a>=-1e-6)&(b>=-1e-6)&(a+b<=1+1e-6);assert q.any()
 y=T[q,0,1]+a[q]*(T[q,1,1]-T[q,0,1])+b[q]*(T[q,2,1]-T[q,0,1])
 assert np.ptp(y)<.005,(y,x,z);return float(y.mean())
results=[]
for prefix in ['cp032-nepal','cp034-pleiades']:
 v=np.fromfile(p/f'{prefix}-vb.bin','<f4').reshape(-1,8);f=np.fromfile(p/f'{prefix}-idx.bin','<u4').reshape(-1,3);col=np.fromfile(p/f'{prefix}-color.bin',np.uint8).reshape(-1,4)
 y0=terrain(x,z,v,f,col);y1=terrain(x+2,z,v,f,col);results.append((y0,y1));assert abs(y0+1.65-prior['eye'])<.01
assert np.allclose(results[0],results[1],atol=1e-6)
translated={**prior,'x':x+2,'eye':results[0][1]+1.65,'translated_m':2}
rec={'views':[prior,translated],'exact_pair_shared_geometry':True,'actual_eye_clearance_m':1.65,'source_scope':'existing fictional mountain view repeated with fixed +2m translation; no actual access or walking path'}
(p/'data/cp034-mountain-translation.json').write_text(json.dumps(rec,indent=2)+'\n');print(json.dumps(rec,indent=2))
