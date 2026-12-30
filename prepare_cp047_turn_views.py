#!/usr/bin/env /usr/bin/python3
"""Same exact fictional model eye and two predeclared turned companions."""
from pathlib import Path
import json,numpy as np
p=Path(__file__).parent;d=p/'data';Q=json.load(open(d/'cp045-harmonic-eye-report.json'));v=Q['views'][0];px,pz=v['x'],v['z']
def local(prefix):
 V=np.fromfile(p/f'{prefix}-vb.bin','<f4').reshape(-1,8);F=np.fromfile(p/f'{prefix}-idx.bin','<u4').reshape(-1,3);C=np.fromfile(p/f'{prefix}-color.bin','u1').reshape(-1,4)
 box=(abs(V[:,0]-px)<35)&(abs(V[:,2]-pz)<35)&(V[:,7]==0)&(C[:,3]==0);T=V[F[box[F].all(1)],:3].astype(float);A=T[:,0,[0,2]];ab=T[:,1,[0,2]]-A;ac=T[:,2,[0,2]]-A;det=ab[:,0]*ac[:,1]-ab[:,1]*ac[:,0]
 def ground(x,z):
  u=np.array([x,z])-A;a=(u[:,0]*ac[:,1]-u[:,1]*ac[:,0])/det;b=(ab[:,0]*u[:,1]-ab[:,1]*u[:,0])/det;hit=(a>=-1e-7)&(b>=-1e-7)&(a+b<=1+1e-7);assert hit.any()
  h=T[hit,0,1]+a[hit]*(T[hit,1,1]-T[hit,0,1])+b[hit]*(T[hit,2,1]-T[hit,0,1]);assert np.ptp(h)<.001;return float(h.mean())
 return T,ground
old,og=local('cp045-harmonic');new,ng=local('cp047-turned');assert np.array_equal(old,new)
views=Q['views']+[dict(Q['views'][i],yaw=Q['views'][3]['yaw']) for i in [1,2]]
for a in views:assert abs(og(a['x'],a['z'])+1.65-a['eye'])<1e-6 and abs(ng(a['x'],a['z'])+1.65-a['eye'])<1e-6
r={'scope':'Unchanged original three forward and one turned virtual pose, additional turned translations reuse exact horizontal positions and supported eye heights. No real access/route/safety claim.','views':views,'old_new_exact_local_triangles':len(old),'same_exact_eye_clearance_m':1.65,'preceding_actual_eye_contact_samples_preserved':len(Q['sampled_contact'])}
(d/'cp047-turn-views.json').write_text(json.dumps(r,indent=2)+'\n');print(r)
