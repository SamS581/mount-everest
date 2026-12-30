#!/usr/bin/env python3
"""Exact triangle-ground eye support and predeclared matched/new model apex.
No actual summit, present conditions, real ascent/access or route claim.
"""
from pathlib import Path
import numpy as np,json
p=Path(__file__).parent;d=p/'data';old=json.load(open(d/'cp040-peak-baseline.json'))
V=np.fromfile(p/'cp040-peak-native-vb.bin','<f4').reshape(-1,8);F=np.fromfile(p/'cp040-peak-native-idx.bin','<u4').reshape(-1,3);C=np.fromfile(p/'cp040-peak-native-color.bin',np.uint8).reshape(-1,4)
p0=old['views'][0];peak=np.argmax(np.where((V[:,7]==0)&(C[:,3]==0),V[:,1],-1e8));X,Y,Z=map(float,V[peak,:3])
def evaluator(x,z):
 box=(abs(V[:,0]-x)<75)&(abs(V[:,2]-z)<75)&(V[:,7]==0)&(C[:,3]==0);T=V[F[box[F].all(axis=1)],:3].astype(float)
 A=T[:,0,[0,2]];ab=T[:,1,[0,2]]-A;ac=T[:,2,[0,2]]-A;det=ab[:,0]*ac[:,1]-ab[:,1]*ac[:,0];assert abs(det).min()>0
 def ground(x,z):
  u=np.array([x,z])-A;a=(u[:,0]*ac[:,1]-u[:,1]*ac[:,0])/det;b=(ab[:,0]*u[:,1]-ab[:,1]*u[:,0])/det
  ok=(a>=-1e-7)&(b>=-1e-7)&(a+b<=1+1e-7);assert ok.any()
  y=T[ok,0,1]+a[ok]*(T[ok,1,1]-T[ok,0,1])+b[ok]*(T[ok,2,1]-T[ok,0,1]);assert np.ptp(y)<.001
  return float(y.mean())
 return ground
g=evaluator(p0['x'],p0['z']);g2=evaluator(X,Z)
views=[{**a,'eye':g(a['x'],a['z'])+1.65} for a in old['views']]
samples=[{**a,'eye':g(a['x'],a['z'])+1.65} for a in old['contact_samples']]
highest=[{**a,'x':X+a['translated_m'],'z':Z,'eye':g2(X+a['translated_m'],Z)+1.65} for a in old['views']]
peak_samples=[{**a,'x':X+a['translated_m'],'z':Z,'eye':g2(X+a['translated_m'],Z)+1.65} for a in old['contact_samples']]
assert abs(g2(X,Z)-Y)<.001
rep={'scope':'Fictional matched model pose and new highest native-support approximation; no exact summit/current conditions or real route/access claim.','prior_model_peak_m':old['highest_existing_model_elevation_m'],'native_candidate_maximum_m':Y+5000,'candidate_previous_model_pose_elevation_m':views[0]['eye']+5000-1.65,'raw_source_maximum_m':json.load(open(d/'cp040-summit-source-audit.json'))['published_source_crop_peak_m'],'max_matched_eye_adjustment_m':max(abs(a['eye']-b['eye']) for a,b in zip(views,old['views'])),'new_model_peak_relative_shift_m':float(np.hypot(X-p0['x'],Z-p0['z'])),'actual_contact_samples_count':len(samples)+len(peak_samples),'eye_clearance_m':1.65,'views':views,'highest_views':highest,'matched_contact_samples':samples,'highest_contact_samples':peak_samples}
(d/'cp040-peak-native-views.json').write_text(json.dumps(rep,indent=2)+'\n')
print(json.dumps({k:v for k,v in rep.items() if not isinstance(v,list)},indent=2))
