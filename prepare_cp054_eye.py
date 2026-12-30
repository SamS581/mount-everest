#!/usr/bin/env /usr/bin/python3
"""Exact local triangle eye contact for fictional render-space scene.
Old absolute eye may float; never real standing/access or route."""
from pathlib import Path
import json,hashlib,numpy as np
p=Path(__file__).parent;d=p/'data';Q=json.load(open(d/'cp047-turn-views.json'));v=Q['views'][0];px,pz=v['x'],v['z'];yaw=v['yaw'];dir=np.array([np.cos(yaw),np.sin(yaw)])
def geometry(prefix):
 V=np.fromfile(p/f'{prefix}-vb.bin','<f4').reshape(-1,8);F=np.fromfile(p/f'{prefix}-idx.bin','<u4').reshape(-1,3);C=np.fromfile(p/f'{prefix}-color.bin','u1').reshape(-1,4)
 box=(abs(V[:,0]-px)<65)&(abs(V[:,2]-pz)<65)&(V[:,7]==0)&(C[:,3]==0)
 tris=F[box[F].all(1)];T=V[tris,:3].astype(float);A=T[:,0,[0,2]];ab=T[:,1,[0,2]]-A;ac=T[:,2,[0,2]]-A;det=ab[:,0]*ac[:,1]-ab[:,1]*ac[:,0];assert (abs(det)>1e-8).all()
 def ground(x,z):
  u=np.array([x,z])-A;alpha=(u[:,0]*ac[:,1]-u[:,1]*ac[:,0])/det;beta=(ab[:,0]*u[:,1]-ab[:,1]*u[:,0])/det;hit=(alpha>=-1e-7)&(beta>=-1e-7)&(alpha+beta<=1+1e-7);assert hit.any()
  h=T[hit,0,1]+alpha[hit]*(T[hit,1,1]-T[hit,0,1])+beta[hit]*(T[hit,2,1]-T[hit,0,1]);assert np.ptp(h)<.001
  return float(h.mean())
 return T,ground
old,og=geometry('cp047-turned');new,ng=geometry('cp054-pleiades-near')
res=[]
for a in Q['views']:
 x,z=a['x'],a['z'];oldground=og(x,z);newground=ng(x,z);assert abs(oldground+1.65-a['eye'])<1e-5
 res.append(dict(a,eye=newground+1.65,prior_eye=a['eye'],fixed_prior_eye_new_ground_clearance_m=a['eye']-newground,vertical_eye_shift_m=newground-oldground))
for a in res:a['fixed_absolute_eye_render_valid']=a['fixed_prior_eye_new_ground_clearance_m']>.4
# Exact piecewise triangle intersection along the short fictional comparison
# segment, no usable real traversal or safety inference.
T=new;centre=np.array([px,pz]);edges=np.concatenate([T[:,[a,b]][:,:,[0,2]] for a,b in [(0,1),(1,2),(2,0)]])
u=edges[:,0]-centre;e=edges[:,1]-edges[:,0];cross=dir[0]*e[:,1]-dir[1]*e[:,0];ok=abs(cross)>1e-9;t=np.zeros(len(edges));b=np.zeros(len(edges));t[ok]=(u[ok,0]*e[ok,1]-u[ok,1]*e[ok,0])/cross[ok];b[ok]=(u[ok,0]*dir[1]-u[ok,1]*dir[0])/cross[ok]
breaks=sorted(set([-4.,4.,*t[ok&(b>=-1e-7)&(b<=1+1e-7)&(t>-4)&(t<4)].tolist()]))
def pose(t):
 x,z=centre+dir*t;return {'t':float(t),'eye':ng(x,z)+1.65,'old_eye':og(x,z)+1.65}
knots=[pose(t) for t in breaks];samples=[pose(t) for t in np.linspace(-4,4,81)]
err=max(abs(pose((a['t']+b['t'])/2)['eye']-(a['eye']+b['eye'])/2) for a,b in zip(knots[:-1],knots[1:]));assert err<.001
reg=json.load(open(d/'cp054-source-alignment-report.json'))
r={'scope':'Fictional scenic model camera at same horizontal xz/orientation. Old absolute eye may float/be embedded after separately dated geometry; corrected actual mesh eye 1.65m, not real conditions/access/foothold.','prior_absolute_camera_views':Q['views'],'views':res,'eye_clearance_m':1.65,'exact_model_contact_samples':len(samples),'segment_triangle_knots':knots,'sampled_contact':samples,'between_knots_midpoint_residual_m':err,'max_abs_eye_change_0_1m_translation_m':float(max(abs(np.diff([a['eye'] for a in samples])))),'candidate_relative_registration_held_MAE_m':reg['held_stable_aligned']['MAE_m'],'fixed_absolute_valid_count':sum(a['fixed_absolute_eye_render_valid'] for a in res)}
(d/'cp054-eye-report.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps({k:v for k,v in r.items() if k not in ['sampled_contact','segment_triangle_knots','prior_absolute_camera_views']},indent=2))
