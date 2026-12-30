#!/usr/bin/env /usr/bin/python3
"""Actual triangular heightfield derivatives, optional dated source only."""
from pathlib import Path
import hashlib,json
import numpy as np
from osgeo import gdal
from pyproj import Transformer
from scipy.ndimage import map_coordinates,distance_transform_edt
from matplotlib.tri import Triangulation,LinearTriInterpolator
p=Path(__file__).parent;d=p/'data';gdal.UseExceptions()
def sha(x):return hashlib.sha256(x.read_bytes()).hexdigest()
rep=json.load(open(d/'cp032-mesh-report.json'))
for name in ('vb','idx','color'):assert sha(p/f'cp032-nepal-{name}.bin')==rep['mesh_hashes'][name]
v=np.fromfile(p/'cp032-nepal-vb.bin','<f4').reshape(-1,8);f=np.fromfile(p/'cp032-nepal-idx.bin','<u4').reshape(-1,3);colors=np.fromfile(p/'cp032-nepal-color.bin',np.uint8).reshape(-1,4)
old=np.fromfile(p/'mesh-vb.bin','<f4').reshape(-1,8)
# Current CP032 exact native mesh, including actual transition geometry.
source_audit=json.load(open(d/'cp032-source-audit.json'))
for n in ['dem','aux']:assert sha(d/f'cp032-nepaldtm-{n}.tif')==source_audit['source_crop_checksums'][n]
ds=gdal.Open(str(d/'cp032-nepaldtm-dem.tif'));H=ds.ReadAsArray();gt=ds.GetGeoTransform()
aux=gdal.Open(str(d/'cp032-nepaldtm-aux.tif')).ReadAsArray()
valid=(aux[0]==1)&(aux[1]>0)&(aux[1]<=100)&np.isfinite(H)&(H>4000)&(H<9000)
dist=distance_transform_edt(np.pad(valid,1))[1:-1,1:-1]*8
lod=json.load(open(d/'lod-report.json'));s=lod['step_m'];o=lod['origin_px'];b=json.load(open(d/'satellite-acquisition.json'))['grid']['bounds'];merc=(b[2]-b[0])/1024
tf=Transformer.from_crs(3857,32645,always_xy=True)
cam=json.load(open(p/'egl-camera.json'));near=np.asarray(cam['points']+[[x['x'],x['z']] for x in cam['vista']+cam['moraine']],float)
xmin=(257-o)*s;xmax=(398-o)*s;zmin=(412-o)*s;zmax=(526-o)*s
# Include substantial surrounding source mesh for accurate slope samples
# and a bounded local terrain-ray audit. Exclude modeled rock/ice solids.
ground=(v[:,7]<.5)&(colors[:,3]==0)
box=(v[:,0]>=xmin-260)&(v[:,0]<=xmax+260)&(v[:,2]>=zmin-260)&(v[:,2]<=zmax+260)
F=f[ground[f].all(axis=1)&box[f].any(axis=1)]
ids,inv=np.unique(F,return_inverse=True);FT=inv.reshape(-1,3)[:,[0,2,1]]
print('local actual triangle sampler',len(ids),len(FT),flush=True)
mesh=Triangulation(v[ids,0].astype(float),v[ids,2].astype(float),FT)
interp=LinearTriInterpolator(mesh,v[ids,1].astype(float))
def height(x,z):
 a=interp(x,z);return np.asarray(a.filled(np.nan),dtype=float)
def normal(x,z,h):
 dx=(height(x+h,z)-height(x-h,z))/(2*h)
 dz=(height(x,z+h)-height(x,z-h))/(2*h)
 n=np.stack([-dx,np.ones(len(x)),-dz],-1);return n/np.linalg.norm(n,axis=1,keepdims=True)
# Source-qualified actual modified vertices only; no camera support or
# measured geometry changes, no source-normal replacement in dubious cells.
modified=np.r_[np.any(old[:,:6]!=v[:len(old),:6],axis=1),np.ones(len(v)-len(old),bool)]
idx=np.flatnonzero(modified&ground&box);x,z=v[idx,0].astype(float),v[idx,2].astype(float)
R=z/s+o;C=x/s+o;E,N=tf.transform(b[0]+(C+.5)*merc,b[3]-(R+.5)*merc)
u=(E-gt[0])/8-.5;r=(N-gt[3])/-8-.5
S=map_coordinates(valid.astype(float),[r,u],order=1,mode='constant',cval=0)
D=map_coordinates(dist,[r,u],order=1,mode='constant',cval=0)
# Native source sampling at one 8m physical posting in each direction.
n8=normal(x,z,8.);n12=normal(x,z,12.);n4=normal(x,z,4.)
oldN=v[idx,3:6].astype(float)
def angle(a,b):return np.degrees(np.arccos(np.clip(np.sum(a*b,axis=-1),-1,1)))
stable=angle(n8,n12);old12=angle(oldN,n12)
def sm(a,b,x):t=np.clip((x-a)/(b-a),0,1);return t*t*(3-2*t)
radius=np.full(len(x),np.inf)
for px,pz in near:radius=np.minimum(radius,np.hypot(x-px,z-pz))
w=(S>.99999)*sm(16,100,D)*sm(100,180,radius)*(1-sm(9,22,stable))
w=np.where(np.isfinite(n8).all(axis=1)&np.isfinite(n12).all(axis=1),w,0.)
nnew=np.where(w[:,None]>0,n8,oldN)*w[:,None]+oldN*(1-w[:,None]);nnew/=np.linalg.norm(nnew,axis=1,keepdims=True)
out=v.copy();use=w>.001;out[idx[use],3:6]=nnew[use].astype('<f4')
# Bounded actual direct-sun ray audit, separated from correction. Native
# geometry shadows outside local sampler are unknown, so do not change
# inherited global shadow field or western atlas by extrapolation.
rng=np.random.default_rng(33029);pool=np.flatnonzero((w>.80)&np.isfinite(n4).all(axis=1))
choice=rng.choice(pool,min(2400,len(pool)),replace=False)
sx,sy,sz=np.array(lod['sun_east_up_south']);horizontal=np.hypot(sx,sz);dx=sx/horizontal;dz=sz/horizontal;tan=sy/horizontal
origin=height(x[choice],z[choice]);horizon=np.full(len(choice),-np.inf);num=np.zeros(len(choice),int)
for t in np.geomspace(12,2400,60):
 h=height(x[choice]+dx*t,z[choice]+dz*t);ok=np.isfinite(h)
 horizon=np.where(ok,np.maximum(horizon,(h-origin-1.0)/t),horizon);num+=ok
known=(num==60);blocked=horizon>tan+.035
oldshade=v[idx[choice],6];# only local confirmed occlusion, not full-world light
ray={'samples':len(choice),'all_local_samples_covered':int(known.sum()),'local_confirmed_occluded':int(blocked.sum()),'local_occluded_with_old_shade_over_half':int((blocked&(oldshade>.5)).sum()),'covered_2p4km_unoccluded_old_shade_under_half':int((known&~blocked&(oldshade<.5)).sum()),'disposition':'audit only: local 2.4km horizon cannot establish farther-world sun visibility, inherited shadow field and atlas unchanged'}
def metrics(a):
 q=np.asarray(a);q=q[np.isfinite(q)];return {'count':len(q),'median_deg':float(np.median(q)),'p95_deg':float(np.quantile(q,.95))}
assert np.array_equal(out[:,:3],v[:,:3]) and np.array_equal(out[:,6:],v[:,6:])
# Verify all fixed scenic supports exactly and no untouched original normals changed.
for xx,zz in near:
 m=np.hypot(v[:,0]-xx,v[:,2]-zz)<90;assert np.array_equal(out[m],v[m])
assert not np.any(out[:,3:6][~modified]!=v[:,3:6][~modified])
out.astype('<f4').tofile(p/'cp033-normal-vb.bin')
record={'candidate':'optional CP032 geometry exact; one normal-only physical correction','source_posting_m':8,'triangle_sampler_vertices':len(ids),'triangle_sampler_faces':len(FT),'eligible_modified_geometry_vertices':len(idx),'updated_normals':int(use.sum()),'normal_change':metrics(angle(oldN[use],nnew[use])),'old_vs_actual_12m_tangent':metrics(old12[use]),'candidate_vs_actual_12m_tangent':metrics(angle(nnew[use],n12[use])),'native_8m_vs_12m_tangent':metrics(stable[use]),'native_4m_vs_8m_tangent':metrics(angle(n4[use],n8[use])),'actual_local_ray_audit':ray,'exact_XYZ_idx_colour_shadow':True,'exact_90m_eye_support':True,'normal_candidate_sha256':sha(p/'cp033-normal-vb.bin'),'limits':'Finite differences of actual candidate triangle surface at physical scale, not independently measured true slope; preserve source geometry and source strip structures. Local sun ray audit only, no true local weather or terrain access.'}
(d/'cp033-geometric-normal-report.json').write_text(json.dumps(record,indent=2)+'\n');print(json.dumps(record,indent=2))
