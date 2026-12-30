#!/usr/bin/env /usr/bin/python3
"""Numerical independent historical scenic photo vs actual prior 3D sky
silhouette. No photo pixels embedded, no real ascent/access, no current claim."""
from pathlib import Path
import json,zipfile,hashlib, math
from PIL import Image
import numpy as np
from scipy.optimize import differential_evolution
p=Path(__file__).parent;d=p/'data';ref=d/'cp062-reference';cfg=json.load(open(ref/'trace-design.json'));meta=json.load(open(ref/'provenance.json'));src=ref/'pauner-2013-reference.jpg'
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
assert sha(src)==meta['thumbnail_sha256'];rgb=np.array(Image.open(src).convert('RGB'))
raw=json.load(open(d/'cp050-visual-validation.json'));V=json.load(open(d/'cp040-peak-native-views.json'))['highest_views'];W,H=800,450
for a in raw['raw_archives']:
 f=d/a['path'];assert sha(f)==a['sha256']
 with zipfile.ZipFile(f) as z:
  for n in a['files']:
   if n.startswith('egl-cp050-mask') or n.startswith('egl-cp050-candidate'):(p/n).write_bytes(z.read(n))
# Actual topmost terrain raster edge: sky mask white, terrain black. Convert
# observed pixel center to exact camera angle, preserve all eight fixed views.
angles=[];mask_sha={}
for k in range(8):
 f=p/f'egl-cp050-mask-view-{k+1}.png';a=np.asarray(Image.open(f).convert('RGB'))[:,:,0];terrain=a<127;valid=terrain.any(0);y=terrain.argmax(0)[valid]+.5;x=np.arange(W)[valid]+.5;view=V[k];yaw,pitch=view['yaw'],view['pitch'];F=np.array([np.sin(yaw)*np.cos(pitch),np.sin(pitch),-np.cos(yaw)*np.cos(pitch)]);R=np.cross(F,[0,1,0]);R/=np.linalg.norm(R);U=np.cross(R,F);t=np.tan(np.deg2rad(view['vfov']/2));ray=F+(2*x/W-1)[:,None]*R*(W/H*t)+(1-2*y/H)[:,None]*U*t;ray/=np.linalg.norm(ray,axis=1,keepdims=True)
 phi=np.degrees(np.arctan2(ray[:,0],-ray[:,2]))%360;el=np.degrees(np.arcsin(ray[:,1]));angles.append(np.c_[phi,el]);mask_sha[str(k+1)]=sha(f)
A=np.concatenate(angles);grid=np.arange(0,360,.10);curve=np.full(len(grid),np.nan);ix=np.rint(A[:,0]*10).astype(int)%len(grid)
for j,h in zip(ix,A[:,1]):curve[j]=h if not np.isfinite(curve[j]) else max(curve[j],h)
finite=np.isfinite(curve);curve=np.interp(grid,grid[finite],curve[finite],period=360)
trace=np.array(cfg['trace_picks_xy'],float);train=trace[:,0]<cfg['frozen_train_x_lt'];held=~train
def rays(q,xy):
 yaw,pitch,roll,fp=q;yaw,pitch,roll=np.radians([yaw,pitch,roll]);F=np.array([np.sin(yaw)*np.cos(pitch),np.sin(pitch),-np.cos(yaw)*np.cos(pitch)]);R=np.cross(F,[0,1,0]);R/=np.linalg.norm(R);U=np.cross(R,F)
 Rp=np.cos(roll)*R+np.sin(roll)*U;Up=-np.sin(roll)*R+np.cos(roll)*U
 B=F+(xy[:,0]-640)[:,None]/fp*Rp+(480-xy[:,1])[:,None]/fp*Up;B/=np.linalg.norm(B,axis=1,keepdims=True)
 return np.degrees(np.arctan2(B[:,0],-B[:,2]))%360,np.degrees(np.arcsin(B[:,1]))
def residual(q):
 phi,el=rays(q,trace);pred=np.interp(phi,grid,curve,period=360);return el-pred
def objective(q):
 e=residual(q)[train];land=cfg['approximate_landmark_annotation'];phi,el=rays(q,np.array([land['thumbnail_annotation_center_x_y']],float));anchor=np.array([phi[0],el[0]])-land['approx_view_direction_prior_deg'];tol=np.array(land['direction_uncertainty_deg']);# robust Huber, not photo matching
 return np.mean(np.where(abs(e)<1,.5*e*e,abs(e)-.5))+.35*np.sum((anchor/tol)**2)+.10*((q[3]-924)/75)**2
prior=[238,-6,-5,924]
bounds=[cfg['pose_bounds_deg_or_pixels'][k] for k in ['yaw','pitch','roll','focal_pixels']]
fit=differential_evolution(objective,bounds,seed=62015,tol=.001,maxiter=80,popsize=12,polish=True);q=fit.x;e=residual(q);e0=residual(prior)
def stat(e,mask):return dict(count=int(mask.sum()),median_abs_deg=float(np.median(abs(e[mask]))),p90_abs_deg=float(np.quantile(abs(e[mask]),.9)),mean_signed_deg=float(e[mask].mean()))
phi,el=rays(q,trace);ap,ae=rays(q,np.array([cfg['approximate_landmark_annotation']['thumbnail_annotation_center_x_y']],float));anch=np.array([float(ap[0]),float(ae[0])])-cfg['approximate_landmark_annotation']['approx_view_direction_prior_deg'];# source sky gradient and source/model light are distinct conditions, never fit colors.
def region(a,x1,y1,x2,y2):
 b=a[y1:y2,x1:x2].reshape(-1,3).astype(float)/255.;lin=np.where(b<=.04045,b/12.92,((b+.055)/1.055)**2.4);lum=lin@np.array([.2126,.7152,.0722])
 return dict(median_RGB_255=(np.median(b,axis=0)*255).tolist(),median_linear_display_luminance=float(np.median(lum)),p10_p90_linear_display_luminance=np.quantile(lum,[.1,.9]).tolist())
contrast={'historical_sunrise_photo_top_sky':region(rgb,420,55,940,150),'historical_sunrise_photo_lower_sky':region(rgb,420,305,940,335),'historical_sunrise_photo_lit_far_snow':region(rgb,535,387,590,411),'historical_sunrise_photo_blue_shadow_near_snow':region(rgb,460,630,640,760)}
# For reference only, actual CP050 southwest generic-light image; not exact
# camera/photo alignment, do not derive any albedo or correction.
m=np.asarray(Image.open(p/'egl-cp050-candidate-view-6.png').convert('RGB'))
contrast.update(model_generic_southwest_top_sky=region(m,250,10,550,55),model_generic_southwest_lower_sky=region(m,250,125,550,155),model_generic_southwest_bright_snow=region(m,310,285,500,345),model_generic_southwest_shadow=region(m,550,280,650,390))
g=stat(e,held);gate=g['median_abs_deg']<=.75 and g['p90_abs_deg']<=1.5 and g['median_abs_deg']<stat(e0,held)['median_abs_deg'] and (np.abs(anch)<=cfg['approximate_landmark_annotation']['direction_uncertainty_deg']).all()
report={'scope':cfg['scope'],'source_credit_license':meta['credit']+'; '+meta['license'],'source_thumbnail_sha256':meta['thumbnail_sha256'],'mask_SHA256':mask_sha,'trace_license':'Numeric picks attributed to Carlos Pauner reference available CC BY-SA 3.0, no actual photo copied to repository.','train_count':int(train.sum()),'held_count':int(held.sum()),'actual_model_horizon_samples':len(A),'azimuth_grid_filled_fraction':float(finite.mean()),'approximate_prior_yaw_pitch_roll_focal':prior,'fit_yaw_pitch_roll_focal_not_survey':q.tolist(),'approx_anchor_residual_deg':anch.tolist(),'prior_train':stat(e0,train),'prior_held':stat(e0,held),'fit_train':stat(e,train),'fit_held':g,'numeric_gate_pass':bool(gate),'photo_visible_ridge_not_true_skyline':True,'selection':'Withhold exact quantitative pose/photographic match when actual far-ridge visibility and terrain horizon differ; no geometry or lighting changes from fit alone.','trace_rows':[dict(x=float(x),y=float(y),held=bool(h),estimated_azimuth=float(a),estimated_elevation=float(b),model_topmost_terrain_predicted_elevation=float(b-c),residual_deg=float(c)) for (x,y),h,a,b,c in zip(trace,held,phi,el,e)],'separate_display_color_samples_not_albedo_or_equal_conditions':contrast}
(d/'cp062-horizon-audit.json').write_text(json.dumps(report,indent=2));print(json.dumps({k:v for k,v in report.items() if k not in ('trace_rows','mask_SHA256')},indent=2))
