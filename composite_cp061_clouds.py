#!/usr/bin/env /usr/bin/python3
"""Physically bounded offline volume composite of byte-exact existing native
terrain RGB, and matching actual RGB-packed world ray intersections.
Not new runtime, geometry, local weather, surveyed cloud imagery or access."""
from pathlib import Path
from PIL import Image
import numpy as np,json,hashlib,zipfile,math
p=Path(__file__).parent;d=p/'data';cfg=json.load(open(d/'cp061-cloud-design.json'));V=json.load(open(d/'cp040-peak-native-views.json'))['highest_views'];validation=json.load(open(d/'cp050-visual-validation.json'));coord=json.load(open(d/'cp051-coordinate-raw-archives.json'));W,H=800,450;R0=cfg['earth_radius_m'];maxdist=cfg['far_fade_m'][1]
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
# Exact underlying RGB/geometry native renders and recorded masks.
for a in validation['raw_archives']+coord:
 f=d/a['path'];assert sha(f)==a['sha256']
 with zipfile.ZipFile(f) as z:
  assert z.testzip() is None
  for n in a['files']:(p/n).write_bytes(z.read(n))
def cubic(t):return t*t*(3-2*t)
def smooth(a,b,v):return cubic(np.clip((v-a)/(b-a),0,1))
# Non-periodic integer lattice coordinates: reproducible analytic generic density,
# no photo projection and no arbitrary terrain displacement.
def rand2(i,j,seed):
 u=np.asarray(i,dtype=np.int64)*374761393+np.asarray(j,dtype=np.int64)*668265263+int(seed)*1274126177
 u=(u^(u>>13))&0xffffffff;u=(u*1274126177)&0xffffffff;u=(u^(u>>16))&0xffffffff
 return (u.astype(np.float32)/4294967295.)
def noise(x,z,s,seed):
 x=x/s;z=z/s;i=np.floor(x).astype(np.int64);j=np.floor(z).astype(np.int64);u=cubic(x-i);v=cubic(z-j)
 return (1-v)*((1-u)*rand2(i,j,seed)+u*rand2(i+1,j,seed))+v*((1-u)*rand2(i,j+1,seed)+u*rand2(i+1,j+1,seed))
def cloud(x,z,alt):
 n=[noise(x,z,sc,6163+19*k) for k,sc in enumerate(cfg['density_horizontal_scales_m'])]
 broad=sum(w*a for w,a in zip(cfg['horizontal_weights'],n));cover=smooth(cfg['macro_threshold'],.67,broad)
 top=cfg['min_top_m']+(cfg['max_top_m']-cfg['min_top_m'])*smooth(.30,.72,.64*n[0]+.36*n[1]);bottom=cfg['base_m']+250*(1.-n[0])
 v=(alt-bottom)/np.maximum(1,top-bottom)
 envelope=smooth(0.,.17,v)*(1-smooth(.77,1.,v))
 # Organic density variation, 0 outside bounded altitude and cloud cell regions.
 rho=cover*envelope*(.50+.50*n[3]);return rho,np.clip(v,0,1)
def interval(a,b,c,level):
 disc=b*b-4*a*(c-level);good=(disc>=0)&(a>0);root=np.sqrt(np.maximum(disc,0));return (-b-root)/np.maximum(2*a,1e-20),(-b+root)/np.maximum(2*a,1e-20),good
def decode(i,key):
 f=p/f'egl-cp051-peak-world-{key}-view-{i}.png';rgb=np.asarray(Image.open(f).convert('RGB'),np.int32);v=rgb[:,:,0]*65536+rgb[:,:,1]*256+rgb[:,:,2];return v,sha(f)
def srgb_to_lin(a):return np.where(a<=.04045,a/12.92,((a+.055)/1.055)**2.4)
def lin_to_srgb(a):return np.where(a<=.0031308,a*12.92,1.055*np.maximum(a,0)**(1/2.4)-.055)
records=[]
for i,j in enumerate(cfg['fixed_views_zero_based'],1):
 q=V[j];yaw=q['yaw'];pitch=q['pitch'];eye=np.array([q['x'],q['eye'],q['z']],float)
 f=np.array([np.sin(yaw)*np.cos(pitch),np.sin(pitch),-np.cos(yaw)*np.cos(pitch)]);r=np.cross(f,[0,1,0]);r/=np.linalg.norm(r);u=np.cross(r,f);t=np.tan(np.deg2rad(q['vfov']/2))
 x,y=np.meshgrid((np.arange(W)+.5)/W*2-1,1-(np.arange(H)+.5)/H*2)
 ray=f+x[:,:,None]*r*(W/H*t)+y[:,:,None]*u*t;ray/=np.linalg.norm(ray,axis=2,keepdims=True)
 orig=[];source_hash={}
 for key in ['x','y','z']:
  v,h=decode(i,key);orig.append(v);source_hash[key]=h
 pack=np.stack(orig,axis=-1);valid=(pack>0).all(2);xyz=pack/16.-200000.;delta=xyz-eye;rd=delta@f;px=(delta@r)/(rd*t*W/H);py=(delta@u)/(rd*t)
 qerr=np.hypot((px-x)*W/2,(py-y)*H/2);rg=valid&(rd>50);err=np.quantile(qerr[rg],[.5,.95,.99]);assert err[-1]<.40
 maskf=p/f'egl-cp050-mask-view-{j+1}.png';skymask=np.asarray(Image.open(maskf).convert('RGB'))[:,:,0]>127
 mismatch=int((valid==skymask).sum());assert mismatch<10  # exact native sky/terrain registration
 basef=p/f'egl-cp050-candidate-view-{j+1}.png';rgb=np.asarray(Image.open(basef).convert('RGB'));assert rgb.shape==(H,W,3)
 assert sha(basef)==validation['actual_high_matched'][j]['sha256'][1]
 # Terrain first hit bounds the volume integral; all physical directions
 # derive from exact camera, with per-terrain pixel true world intersection.
 depth=np.where(valid,np.maximum(0,np.sum(delta*ray,axis=2))-.3,maxdist)
 depth=np.clip(depth,0,maxdist)
 rr=ray.reshape(-1,3);dep=depth.ravel();vv=valid.ravel()
 # Physical altitude in local tangent geometry, Earth curvature approximation.
 a=(rr[:,0]**2+rr[:,2]**2)/(2*R0);b=rr[:,1]+(eye[0]*rr[:,0]+eye[2]*rr[:,2])/R0;c=eye[1]+5000+(eye[0]**2+eye[2]**2)/(2*R0)
 top1,top2,ht=interval(a,b,c,cfg['max_top_m']);low1,low2,hl=interval(a,b,c,cfg['base_m'])
 # Up to two actual slab intersections along a ray, front-to-back.
 windows=[(top1,np.where(hl,low1,top2)),(low2,top2)]
 trans=np.ones(len(rr),np.float32);energy=np.zeros((len(rr),3),np.float32);samples=0;outside=0;min_support=np.full(len(rr),np.inf);max_support=np.zeros(len(rr))
 for ki,(lo,hi) in enumerate(windows):
  low=np.maximum(0,lo);high=np.minimum(dep,hi);hit=ht&(high>low)&((ki==0)|hl)
  # Camera is physically above cloud band. Never fabricate terrain behind it.
  J=np.flatnonzero(hit);dt=(high[J]-low[J])/cfg['integration_samples_per_interval'];rays=rr[J];s0=low[J]
  if not len(J):continue
  for k in range(cfg['integration_samples_per_interval']):
   ts=s0+(k+.5)*dt;P=eye[None,:]+ts[:,None]*rays
   alt=P[:,1]+5000+(P[:,0]**2+P[:,2]**2)/(2*R0);rho,v=cloud(P[:,0],P[:,2],alt)
   rho*=1-smooth(*cfg['far_fade_m'],np.hypot(P[:,0],P[:,2]))
   opacity=1-np.exp(-cfg['density_extinction_per_m']*rho*dt)
   # Plausible diffuse multiple-scattering proxy (not full radiative transfer):
   # illuminated tops bright, dense lower layer softer gray, distance haze neutral.
   top=smooth(.05,.90,v);light=.68+.32*top
   color=np.array(cfg['generic_cloud_scattering_linear_rgb'])[None,:]*light[:,None]
   fog=smooth(18000,85000,ts)*.35;color=color*(1-fog[:,None])+np.array([.58,.64,.74])[None,:]*fog[:,None]
   accum=trans[J]*opacity;energy[J]+=accum[:,None]*color;trans[J]*=1-opacity
   positive=opacity>1e-6;samples+=int(positive.sum());outside+=int((positive&(ts>dep[J])).sum());min_support[J]=np.minimum(min_support[J],np.where(positive,ts,np.inf));max_support[J]=np.maximum(max_support[J],np.where(positive,ts,0))
 assert outside==0
 alpha=1-trans.reshape(H,W);C=srgb_to_lin(rgb.astype(float)/255)
 result=lin_to_srgb(energy.reshape(H,W,3)+C*trans.reshape(H,W,1));out=np.rint(np.clip(result,0,1)*255).astype(np.uint8);out[alpha<=1e-7]=rgb[alpha<=1e-7]
 assert np.array_equal(out[alpha<=1e-7],rgb[alpha<=1e-7])
 F=p/f'cp061-offline-cloud-view-{i}.png';M=p/f'cp061-offline-opacity-view-{i}.png';Image.fromarray(out).save(F);Image.fromarray(np.rint(alpha*255).astype(np.uint8)).save(M)
 actual_affected=alpha>.08;opaque=alpha>.60
 records.append(dict(source_view=j+1,archived_coordinate_view=i,RGB_source_sha256=sha(basef),coordinate_sha256=source_hash,sky_mask_sha256=sha(maskf),projection_error_pixel_p50_p95_p99=err.tolist(),sky_terrain_mismatch_pixels=mismatch,positive_volume_samples=samples,samples_behind_terrain=outside,actual_frame_opacity_gt08_fraction=float(actual_affected.mean()),actual_frame_opacity_gt60_fraction=float(opaque.mean()),actual_terrain_opacity_gt08_pixels=int((actual_affected&valid).sum()),actual_sky_opacity_gt08_pixels=int((actual_affected&~valid).sum()),opacity_mean=float(alpha.mean()),unaffected_rgb_exact=True,RGB_composite_sha256=sha(F),opacity_sha256=sha(M)))
 print(json.dumps(records[-1]),flush=True)
(d/'cp061-offline-cloud-actual.json').write_text(json.dumps({'scope':cfg['scope'],'configuration_sha256':sha(d/'cp061-cloud-design.json'),'raw_RGB_archives':validation['raw_archives'],'raw_world_archives':coord,'records':records,'no_new_native_render':True},indent=2))
