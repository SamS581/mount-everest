#!/usr/bin/env /usr/bin/python3
"""Bounded snow skin on exact March2017 dated scene, generic scan only.
Measured base remains byte exact on disk. This virtual scene is not real-world
terrain/access/route advice; snow thickness, drift morphology and date inferred.
"""
from pathlib import Path
import numpy as np,json,hashlib
from scipy.ndimage import map_coordinates,gaussian_filter
from pyproj import Transformer
p=Path(__file__).parent;d=p/'data'
# Reuse exact qualified CP034 source mask, not new source/geometry claims.
s=(p/'prepare_cp036_scenic_vista.py').read_text()
a=s.index('from pathlib import Path');b=s.index('# deterministic grid')
exec(compile(s[a:b],'<CP034 source support>','exec'))
snowRep=json.load(open(d/'cp037-snow-scan-report.json'))
raw=d/'cp037-snow02-256-height.u16';assert hashlib.sha256(raw.read_bytes()).hexdigest()==snowRep['derived_sha256']
snow=np.fromfile(raw,'<u2').reshape(256,256).astype(np.float32)/65535
# Generic normalized height, no absolute thickness metadata. Conservative
# percentile clipping, nonperiodic rotation blends, broad lowpass analogue.
lo,hi=np.percentile(snow,[1,99]);snow=np.clip((snow-lo)/(hi-lo),0,1)
fine=gaussian_filter(snow,2.5,mode='wrap');medium=gaussian_filter(snow,9,mode='wrap');wide=gaussian_filter(snow,20,mode='wrap')
scene=json.load(open(d/'cp036-scenic-vista.json'));px,pz=scene['views'][0]['x'],scene['views'][0]['z']
oldv=np.fromfile(p/'cp034-pleiades-vb.bin','<f4').reshape(-1,8);oldf=np.fromfile(p/'cp034-pleiades-idx.bin','<u4').reshape(-1,3);oldc=np.fromfile(p/'cp034-pleiades-color.bin',np.uint8).reshape(-1,4);oldN=len(oldv)
for k,A in [('vb',oldv),('idx',oldf),('color',oldc)]:
 assert hashlib.sha256(A.tobytes()).hexdigest()==json.load(open(d/'cp034-mesh-report.json'))['mesh_hashes'][k]
bounds=json.load(open(d/'satellite-acquisition.json'))['grid']['bounds'];merc=(bounds[2]-bounds[0])/1024;lod=json.load(open(d/'lod-report.json'));st=lod['step_m'];o=lod['origin_px']
tf=Transformer.from_crs(3857,32645,always_xy=True)
def smooth(a,b,x):
 t=np.clip((x-a)/(b-a),0,1);return t*t*(3-2*t)
def support(x,z):
 r=z/st+o;c=x/st+o
 X=bounds[0]+(c+.5)*merc;Y=bounds[3]-(r+.5)*merc
 ee,nn=tf.transform(X,Y);u=(ee+Xoff-gt[0])/4-.5;v=(nn+Yoff-gt[3])/-4-.5
 m=map_coordinates(valid.astype(np.float32),[v,u],order=1,mode='constant',cval=0)
 D=map_coordinates(dist,[v,u],order=1,mode='constant',cval=0)
 return smooth(4,18,D)*(m>.99999)
def sample(A,x,z,metres,angle,ox,oz):
 co=np.cos(angle);si=np.sin(angle);u=(co*x-si*z)/metres+ox;v=(si*x+co*z)/metres+oz
 return map_coordinates(A,[np.mod(v,1)*256,np.mod(u,1)*256],order=1,mode='grid-wrap')
def height(x,z):
 r=np.hypot(x-px,z-pz);X=x-px;Z=z-pz
 weight=(1-smooth(54,83,r))*support(x,z)
 # Macro fields are inferred scaled analogues with distinct orientations.
 # Real 2m source scale is used only for the actual fine scan.
 blend=smooth(.25,.75,sample(wide,X,Z,27.,.29,.23,.15))
 fine2=(1-blend)*sample(fine,X,Z,2.,.2,.12,.82)+blend*sample(fine,X,Z,2.,1.093,.76,.37)
 meso=sample(medium,X,Z,9.5,.57,.34,.61)
 macro=sample(wide,X,Z,24.,-.43,.79,.14)
 # Centred at native surface; not measured snow thickness. Fine surface
 # fades with radial world-space LOD, never with moving camera.
 dh=(.14*(fine2-.5)*(1-smooth(22,42,r))+.36*(meso-.5)+.56*(macro-.5))
 return (weight*dh).astype(np.float32),weight
# Displacement skin and shared-edge conforming tessellation, retaining exact
# base interpolation before displacement. Work on a bounded local face list.
v=oldv.copy();f=oldf.copy();baseY=oldv[:,1].copy();mask=(v[:,7]==0)&(oldc[:,3]==0)
local=(np.hypot(v[:,0]-px,v[:,2]-pz)<102)&mask
localfaces=np.flatnonzero(local[f].any(axis=1)&mask[f].all(axis=1))
lf=f[localfaces].copy();keep=np.ones(len(f),bool);keep[localfaces]=False;outside=f[keep]
del f,keep
ix=np.flatnonzero(local);dh,w=height(v[ix,0],v[ix,2]);v[ix,1]+=dh
W=np.zeros(len(v),np.float32);W[ix]=w
rounds=[]
def boundary(A):
 ed=np.sort(np.vstack([A[:,[0,1]],A[:,[1,2]],A[:,[2,0]]]),axis=1);u,c=np.unique(ed,axis=0,return_counts=True);assert c.max()<=2;return u[c==1]
outer=boundary(lf)
# Local array selection only; each edge shared by two triangles; no T-junction.
for step in range(8):
 e=np.stack([lf[:,[0,1]],lf[:,[1,2]],lf[:,[2,0]]],1).astype(np.int64);e.sort(axis=-1);keys=e[:,:,0]*len(v)+e[:,:,1]
 uni,inv,cnt=np.unique(keys,return_inverse=True,return_counts=True);a=uni//len(v);b=uni%len(v)
 x=(v[a,0]+v[b,0])*.5;z=(v[a,2]+v[b,2])*.5;r=np.hypot(x-px,z-pz)
 lens=np.hypot(v[b,0]-v[a,0],v[b,2]-v[a,2])
 # Adaptive static geometric LOD, 0.16m near, 0.5m middle, 1.6m outer.
 target=.16+.42*smooth(18,36,r)+1.04*smooth(36,64,r)
 dh,w=height(x,z);ee=np.flatnonzero((cnt==2)&(lens>target)&(w>0.002))
 if not len(ee):break
 lookup=np.full(len(uni),-1,np.int64);lookup[ee]=np.arange(len(v),len(v)+len(ee));mid=lookup[inv].reshape(len(lf),3)
 by=(baseY[a[ee]]+baseY[b[ee]])*.5;nv=(v[a[ee]]+v[b[ee]])*.5;nv[:,1]=by+dh[ee];nv[:,7]=0
 v=np.vstack([v,nv.astype('<f4')]);baseY=np.r_[baseY,by];W=np.r_[W,w[ee]]
 take=(mid>=0).any(axis=1);removed=lf[take];rr=mid[take];rep=[]
 for i,m in zip(removed,rr):
  a,b,c=map(int,i);u,z,w=map(int,m);count=(u>=0)+(z>=0)+(w>=0)
  if count==3:rep.extend(((a,u,w),(u,b,z),(w,z,c),(u,z,w)))
  elif count==1:
   if u>=0:rep.extend(((a,u,c),(u,b,c)))
   elif z>=0:rep.extend(((b,z,a),(z,c,a)))
   else:rep.extend(((c,w,b),(w,a,b)))
  else:
   if u>=0 and z>=0:rep.extend(((u,b,z),(a,u,z),(a,z,c)))
   elif z>=0 and w>=0:rep.extend(((z,c,w),(b,z,w),(b,w,a)))
   else:rep.extend(((w,a,u),(c,w,u),(c,u,b)))
 nf=np.asarray(rep,'<u4');assert np.array_equal(boundary(removed),boundary(nf))
 T=v[nf,:3];mn=float(np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0])[:,1].min());assert mn>0
 lf=np.vstack([lf[~take],nf]);rounds.append({'round':step+1,'split_edges':len(ee),'local_faces':len(lf),'positive_min_projected_double_area':mn});print(rounds[-1],flush=True)
assert np.array_equal(outer,boundary(lf))
T=v[lf,:3];n=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]);acc=np.zeros((len(v),3),np.float32)
for j in range(3):np.add.at(acc,lf[:,j],n)
use=(W>0)&(np.linalg.norm(acc,axis=1)>1e-9);v[use,3:6]=acc[use]/np.linalg.norm(acc[use],axis=1,keepdims=True)
assert np.array_equal(v[:oldN][W[:oldN]==0],oldv[W[:oldN]==0])
assert np.array_equal(v[:oldN][outer.ravel()],oldv[outer.ravel()])
assert np.all(np.isfinite(v));f=np.vstack([outside,lf]);assert f.max()<len(v)
# Exact horizontal interpolation on emitted triangle topology, bounded local
# sunlight samples. Preserve original registered shade elsewhere; never clear
# existing distant occlusion. This is virtual illumination, not local weather.
import matplotlib.tri as mtri
verts=np.unique(lf);fi=np.searchsorted(verts,lf)
tri=mtri.Triangulation(v[verts,0],v[verts,2],triangles=fi[:,[0,2,1]])
inter=mtri.LinearTriInterpolator(tri,v[verts,1])
sun=np.asarray(lod['sun_east_up_south']);sh=np.hypot(sun[0],sun[2])
ids=np.flatnonzero(W>0);P=v[ids,:3].astype(float);occluded=np.zeros(len(ids),bool);tested=0
for step in [.10,.20,.40,.80,1.60,3.20,6.40]:
 sample=inter(P[:,0]+sun[0]*step/sh,P[:,2]+sun[2]*step/sh)
 mask=~np.ma.getmaskarray(sample);tested+=int(mask.sum());occluded|=mask&(sample.filled(-1e9)>P[:,1]+step*sun[1]/sh+.004)
v[ids[occluded],6]*=.12
print('local terrain confirmed sun occlusions',int(occluded.sum()),'of',len(ids),'sample tests',tested,flush=True)
col=np.vstack([oldc,np.zeros((len(v)-oldN,4),np.uint8)])
# Save exact candidate, not the base.
for k,A in [('vb',v.astype('<f4')),('idx',f.astype('<u4')),('color',col)]:A.tofile(p/f'cp037-snow-{k}.bin')
# Exact triangle-ground sample for each prior and translated fictional pose.
mask=(np.abs(v[:,0]-px)<18)&(np.abs(v[:,2]-pz)<18)&(v[:,7]==0)&(col[:,3]==0)
F=f[mask[f].all(axis=1)];T=v[F,:3].astype(float);A=T[:,0,[0,2]];ab=T[:,1,[0,2]]-A;ac=T[:,2,[0,2]]-A;det=ab[:,0]*ac[:,1]-ab[:,1]*ac[:,0]
assert abs(det).min()>0
def ground(x,z):
 u=np.array([x,z])-A;a=(u[:,0]*ac[:,1]-u[:,1]*ac[:,0])/det;b=(ab[:,0]*u[:,1]-ab[:,1]*u[:,0])/det
 yes=(a>=-1e-7)&(b>=-1e-7)&(a+b<=1+1e-7);assert yes.any()
 y=T[yes,0,1]+a[yes]*(T[yes,1,1]-T[yes,0,1])+b[yes]*(T[yes,2,1]-T[yes,0,1]);assert np.ptp(y)<.001
 return float(y.mean())
views=[{**a,'eye':ground(a['x'],a['z'])+1.65} for a in scene['views']]
support_samples=[{**a,'eye':ground(a['x'],a['z'])+1.65} for a in scene['virtual_motion']['samples']]
rep={'scope':'Modeled virtual scenic snow skin on exact native March2017 source geometry; no ground/snow survey, actual route or current conditions.',
 'scan':'CC0 Snow02 actual 2m generic scan; broad fields 9.5m and 24m inferred scaled analogues. Amplitudes 0.14,0.36,0.56m normalized weights are modeling values, not measured thickness.',
 'base_unchanged_on_disk':True,'original_vertices':oldN,'vertex_count':len(v),'triangles':len(f),'new_vertices':len(v)-oldN,'exact_boundary_edges':len(outer),'bounds_radius_m':83,'rounds':rounds,
 'displacement_min_m':float(np.min(v[:,1]-baseY)),'displacement_max_m':float(np.max(v[:,1]-baseY)),'displacement_abs_p95_m':float(np.percentile(np.abs(v[W>0,1]-baseY[W>0]),95)),
 'bounded_exact_topology_solar_samples':tested,'vertices_with_confirmed_local_occlusion':int(occluded.sum()),'contact_count':len(support_samples),'camera_height_m':1.65,'max_eye_delta_m':max(abs(a['eye']-b['eye']) for a,b in zip(views,scene['views'])),'views':views,'contact_samples':support_samples,
 'hashes':{k:hashlib.sha256((p/f'cp037-snow-{k}.bin').read_bytes()).hexdigest() for k in ['vb','idx','color']}}
(d/'cp037-snow-skin-report.json').write_text(json.dumps(rep,indent=2)+'\n')
print(json.dumps({k:v for k,v in rep.items() if k!='contact_samples'},indent=2),flush=True)
