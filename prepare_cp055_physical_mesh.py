#!/usr/bin/env python3
"""Bounded physical still geometry from exact CP054 terrain; preserve actual
vertices/triangles, no generated relief, local mineral or real access claim."""
from pathlib import Path
import json,hashlib,base64
import numpy as np
from scipy.ndimage import map_coordinates
from PIL import Image
p=Path(__file__).parent;d=p/'data';out=d/'cp055-assets';out.mkdir(exist_ok=True)
oldhash=json.loads((d/'cp054-mesh-report.json').read_text())['mesh_hashes']
def sha(f):return hashlib.file_digest(open(f,'rb'),'sha256').hexdigest()
for k,h in oldhash.items():assert sha(p/f'cp054-pleiades-near-{k}.bin')==h
V=np.memmap(p/'cp054-pleiades-near-vb.bin',dtype='<f4',mode='r').reshape(-1,8);F=np.memmap(p/'cp054-pleiades-near-idx.bin',dtype='<u4',mode='r').reshape(-1,3);C=np.memmap(p/'cp054-pleiades-near-color.bin',dtype=np.uint8,mode='r').reshape(-1,4)
views=json.load(open(d/'cp054-eye-report.json'))['views'];Q=views[0];origin=np.array([Q['x'],Q['eye']-1.65,Q['z']])
S=np.array(json.load(open(d/'lod-report.json'))['sun_east_up_south']);S/=np.linalg.norm(S)
# Camera ray coverage audited before cropping; include sun-shadow corridor
# from every prev visible ray until global model max height, plus margins.
B=[-9000.,-3400.,200.,6700.];x0,x1,z0,z1=B
visible=[];top=float(V[:,1].max())
for tag,i in [('world',1),('candidate-world',1)]:
 coords=[]
 for a in 'xyz':
  q=np.asarray(Image.open(p/f'egl-cp047-{tag}-{a}-view-{i}.png')).astype(np.int32);coords.append(((q[:,:,0]<<16)|(q[:,:,1]<<8)|q[:,:,2])/16-200000)
 q=np.stack(coords,axis=-1);q=q[q[:,:,1]>-1500]
 end=q+(np.maximum(0,top-q[:,1])/S[1])[:,None]*S[None]
 def inside(v):return (v[:,0]>=x0)&(v[:,0]<=x1)&(v[:,2]>=z0)&(v[:,2]<=z1)
 visible.append(dict(tag=tag,actual_prior_terrain_pixels=len(q),within_crop=int(inside(q).sum()),sun_upper_endpoint_inside=int(inside(end).sum()),upper_endpoint_bounds_xz=[end[:,[0,2]].min(0).tolist(),end[:,[0,2]].max(0).tolist()]))
 assert inside(q).all() and inside(end).all()
# Select exact intersecting terrain triangles using bbox in chunks.
parts=[]
for a in range(0,len(F),200000):
 t=F[a:a+200000];z=V[t,:3]
 ok=(z[:,:,0].max(1)>=x0)&(z[:,:,0].min(1)<=x1)&(z[:,:,2].max(1)>=z0)&(z[:,:,2].min(1)<=z1);parts.append(t[ok])
F0=np.concatenate(parts);ids,idx=np.unique(F0,return_inverse=True);idx=idx.reshape(-1,3).astype(np.int32);A=np.asarray(V[ids]);col=np.asarray(C[ids])/255.
assert np.array_equal(ids[idx],F0)
# Proper orientation preserving E/N/up local coordinates, no position change.
q=A[:,:3].astype(np.float64)-origin;verts=np.asarray(q[:,[0,2,1]]*np.array([1,-1,1]),np.float32)
normal=np.asarray(A[:,[3,5,4]]*np.array([1,-1,1]),np.float32)
assert np.isfinite(verts).all()
def read(name,key=None):
 j=json.loads((d/name).read_text());j=j[key] if key else j
 b=base64.b64decode(j['b64']);assert hashlib.sha256(b).hexdigest()==j['sha256']
 return np.frombuffer(b,np.uint8).reshape(j['height'],j['width'],-1).astype(np.float32)/255
def sm(a,b,x):u=np.clip((x-a)/(b-a),0,1);return u*u*(3-2*u)
def mix(a,b,w):return a*(1-w)+b*w
def sample(img,uv):
 h,w=img.shape[:2];u=uv[:,0]*w-.5;v=uv[:,1]*h-.5
 return np.stack([map_coordinates(img[:,:,k],[v,u],order=1,mode='nearest') for k in range(img.shape[2])],axis=1)
x,z=A[:,0],A[:,2];alt=A[:,1]+5000.;ny=np.clip(A[:,4],-1,1);kind=A[:,7]
uv=(A[:,[0,2]]/33.74669813433422+511.5)/1024
sat=sample(read('satellite-appearance.json','mask'),uv);snow=sm(.23,.83,sm(.58,.92,ny))*sm(5150,5800,alt);snow=mix(snow,sat[:,0],sat[:,1]*.94)
mUV=(A[:,[0,2]]/33.74669813433422+511-np.array([526.,532.]))/152+.5
mount=sample(read('mountain-material.json','mask'),mUV);fade=sm(0,.06,np.min(np.minimum(mUV,1-mUV),axis=1));snow=mix(snow,mount[:,0],mount[:,1]*fade*.86)
# Historical GFZ debris map and RGI context, separate source years.
wuv=(A[:,[0,2]]/33.74669813433422+511-np.array([340.,530.]))/240+.5
gc=sample(read('glacier-context-material.json'),wuv)
edge=sm(0,.025,np.min(np.minimum(wuv,1-wuv),axis=1))
r=np.hypot(x+7650.,z-950.);debris=gc[:,1]*edge*(1-sm(2000.,2600.,r))*(1-sm(.01,.10,kind))
snow=mix(snow,.06+.22*(1-gc[:,2]),debris*.95);snow=mix(snow,0,np.clip(kind,0,1));snow=mix(snow,1,sm(1.2,1.8,kind))
# Material mixture, not measured albedo or actual snow depth. Color scans
# used only at published physical scale. Unmapped steep rock uses generic
# cliff texture; mapped older debris and broad low slopes use generic grit.
cliff=(1-debris)*sm(.25,.70,1-ny);grit=(1-cliff)*(1-snow);cliff*=1-snow
weights=np.asarray(np.stack([snow,grit,cliff,debris],axis=1),np.float32)
assert np.max(abs(weights[:,:3].sum(1)-1))<1e-5
np.savez_compressed(out/'physical-mesh.npz',vertices=verts,normals=normal,faces=idx,weights=weights,scan=np.asarray(col,np.float32),original_ids=ids)
rep=dict(scope='Exact CP054 dated source mesh subset for bounded physical still; no generated geometry, real access, current conditions or true local geology. Material weights from separate dated broad source proxies and inferred physical class.',mesh_source=oldhash,subset_world_bounds_xz=B,source_actual_visibility_and_solar_bound=visible,vertices=len(verts),triangles=len(idx),bounding_local_xyz=[verts.min(0).tolist(),verts.max(0).tolist()],origin_world_east_up_south=origin.tolist(),blender_generic_sun_direction=[float(S[0]),float(-S[2]),float(S[1])],source_material_weights_mean=weights.mean(0).tolist(),exact_original_triangles=True,vertex_sample_coordinates_exact_relative_transform=True,vertex_normal_original_preserved=True,mesh_npz_sha256=sha(out/'physical-mesh.npz'),camera_views=views,lighting_context_limit='Full exact visible prior scene and conservative direct-sun occluder bound; finite mesh beyond crop not modeled for global indirect bounce.',cycles_projection_reference='https://raw.githubusercontent.com/blender/blender/v4.3.2/intern/cycles/kernel/camera/projection.h')
(d/'cp055-physical-mesh-report.json').write_text(json.dumps(rep,indent=2));print(json.dumps({k:v for k,v in rep.items() if k!='camera_views'},indent=2))
