#!/usr/bin/env python3
"""Predeclared independent scenic appearance comparison, not photometric error."""
from pathlib import Path
import json,math
import numpy as np
from PIL import Image
p=Path(__file__).parent;cam=json.loads((p/'egl-camera.json').read_text());norm=lambda x:np.array(x)/np.linalg.norm(x)
mat=json.loads((p/'data/lod-report.json').read_text());sun=norm(mat['sun_east_up_south'])
def image(f):return np.asarray(Image.open(p/f).convert('RGB')).astype(float)/255.
def stats(x):
 if not len(x):return None
 lum=x@np.array([.2126,.7152,.0722]);q=np.percentile(lum,[10,50,90]);return {'n':len(x),'median_RGB_255':np.median(x,axis=0).round(4).tolist(),'median_B_minus_R':float(np.median(x[:,2]-x[:,0])),'luma_p10_p50_p90':q.tolist(),'luma_p90_minus_p10':float(q[2]-q[0])}
def sky_mask(view,shape,group):
 H,W=shape[:2];px,pz,eye=view['x'],view['z'],view['eye'];vista=group=='vista-';moraine=group=='moraine-'
 if vista or moraine:yaw,pitch=view['yaw'],view['pitch']
 else:
  tx,tz=cam['target'];yaw=math.atan2(tx-px,-(tz-pz));pitch=math.atan2(view['targetY']-(eye-1.65),math.hypot(tx-px,tz-pz))*.76
 F=norm([math.sin(yaw)*math.cos(pitch),math.sin(pitch),-math.cos(yaw)*math.cos(pitch)]);R=norm(np.cross(F,[0,1,0]));U=np.cross(R,F)
 if vista:roll=view['roll'];R,U=R*math.cos(roll)+U*math.sin(roll),U*math.cos(roll)-R*math.sin(roll)
 x,y=np.meshgrid((np.arange(W)+.5)*2/W-1,1-(np.arange(H)+.5)*2/H)
 T=math.tan(math.pi*(view['vfov'] if vista or moraine else 50)/360.)
 ray=F+R*x[:,:,None]*W/H*T+U*y[:,:,None]*T;ray/=np.linalg.norm(ray,axis=2,keepdims=True)
 S=norm(json.loads((p/'data/west-vista-material.json').read_text())['sun_east_up_south']) if vista else sun
 k=np.maximum(ray[:,:,1],0)**.53;hz=np.array([.30,.49,.70] if vista else [.65,.78,.90]);zn=np.array([.018,.07,.17] if vista else [.075,.235,.48]);mu=np.maximum(ray@S,0.)
 z=np.clip((mu-.99988)/(.99996-.99988),0,1);t=z*z*(3-2*z)
 out=hz*(1-k[:,:,None])+zn*k[:,:,None]+np.array([.26,.17,.08])*mu[:,:,None]**55+np.array([.64,.54,.34])*t[:,:,None]
 return np.clip(out,0,1)
ref={}
for f,roi in [('holdout-sovernigo-everest-2019.jpg',(0,0,300,120)),('holdout-savage-everest-2007.jpg',(520,15,690,100))]:
 a=image('proof/'+f);x0,y0,x1,y1=roi
 ref[f]={'clear_sky':stats(a[y0:y1,x0:x1].reshape(-1,3)),'broad_terrain_luma':stats(a[int(a.shape[0]*.40):].reshape(-1,3))}
out=[]
for group,views in [(' ',cam['views']),('vista-',cam['vista']),('moraine-',cam['moraine'])]:
 group=group.strip()
 for j,v in enumerate(views):
  f=f'{group}view-{j+1}.png';a=image('egl-cp019-angular-'+f);b=image('egl-cp022-hdr-'+f)
  expected=sky_mask(v,a.shape,group);m=np.max(abs(a-expected),axis=2)<2.0/255.
  out.append({'view':f,'whole_rgb_mae_255':float(abs(a-b).mean()*255),'sky_pixel_count':int(m.sum()),'baseline_sky':stats(a[m]),'hdr_sky':stats(b[m]),'baseline_land':stats(a[~m]),'hdr_land':stats(b[~m]),'land_rgb_mae_255':float(abs(a[~m]-b[~m]).mean()*255),'scope':'Same rendered camera and geometry; sky mask found by exact analytic baseline shader output. Distribution not photographic error.'})
report={'held_reference_appearance':ref,'same_camera':out}
(p/'data/cp022-visual-validation.json').write_text(json.dumps(report,indent=2)+'\n')
for v in out:print(v['view'],round(v['whole_rgb_mae_255'],2),'sky',v['sky_pixel_count'],'median sky B-R',None if v['hdr_sky'] is None else round(v['hdr_sky']['median_B_minus_R'],3),'prior',None if v['baseline_sky'] is None else round(v['baseline_sky']['median_B_minus_R'],3),'land',round(v['land_rgb_mae_255'],2),flush=True)
print('reference medians',[(k,v['clear_sky']['median_RGB_255'],v['clear_sky']['median_B_minus_R']) for k,v in ref.items()])
