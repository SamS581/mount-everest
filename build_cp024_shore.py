#!/usr/bin/env python3
"""Optional dated lake shore visual detail; no real access or survey.
Refine dry part of CP021 inferred basin, preserve water and exact perimeter."""
from pathlib import Path
import json,base64,hashlib,math
import numpy as np
from scipy.ndimage import map_coordinates,gaussian_filter
p=Path(__file__).parent;lake=json.loads((p/'data/cp021-lake-mesh-report.json').read_text())
v=np.fromfile(p/'lake-vb.bin','<f4').reshape(-1,8);f=np.fromfile(p/'lake-idx.bin','<u4').reshape(-1,3);cl=np.fromfile(p/'lake-color.bin','u1').reshape(-1,4)
s=33.74669813433422;o=511;delta=s/8;c0,c1,r0,r1=249.,251.5,500.5,502.;sub=16
level=lake['estimated_water_surface_m']-5000;waterf=f[-lake['water_triangles']:];groundf=f[:-lake['water_triangles']];old_count=len(v)
C=v[:,0]/s+o;R=v[:,2]/s+o;inside=(C>=c0-.001)&(C<=c1+.001)&(R>=r0-.001)&(R<=r1+.001)&(v[:,7]<.001);active=np.zeros(len(v),bool);active[np.unique(groundf)]=True;inside &= active
ids={(int(round((R[i]-r0)*8)),int(round((C[i]-c0)*8))):int(i) for i in np.where(inside)[0][::-1] if abs((R[i]-r0)*8-round((R[i]-r0)*8))<.002 and abs((C[i]-c0)*8-round((C[i]-c0)*8))<.002}
nx=int((c1-c0)*8);ny=int((r1-r0)*8);H=np.array([[v[ids[j,i],1] for i in range(nx+1)]for j in range(ny+1)])
D=np.array([[v[ids[j,i],6] for i in range(nx+1)]for j in range(ny+1)])
oldNormals=np.array([[v[ids[j,i],3:6] for i in range(nx+1)]for j in range(ny+1)])
xmin=(c0-o)*s;xmax=(c1-o)*s;zmin=(r0-o)*s;zmax=(r1-o)*s
def sample(A,x,z,step):
 u=np.clip((np.asarray(x)-xmin)/step,0,A.shape[1]-1-1e-8);w=np.clip((np.asarray(z)-zmin)/step,0,A.shape[0]-1-1e-8);i=u.astype(int);j=w.astype(int);a=u-i;b=w-j
 return np.where(a+b<=1,(1-a-b)*A[j,i]+a*A[j,i+1]+b*A[j+1,i],(a+b-1)*A[j+1,i+1]+(1-a)*A[j+1,i]+(1-b)*A[j,i+1])
def sm(x):x=np.clip(x,0,1);return x*x*(3-2*x)
w=nx*sub+1;h=ny*sub+1;step=delta/sub
X,Z=np.meshgrid(xmin+np.arange(w)*step,zmin+np.arange(h)*step)
base=sample(H,X,Z,delta);shade=sample(D,X,Z,delta)
mat=json.loads((p/'data/grit-material.json').read_text());q=mat['height'];g=np.frombuffer(base64.b64decode(q['b64']),np.uint8).reshape(q['height'],q['width']).astype(float)/255.
def grit(x,z):
 a=map_coordinates(g,[np.mod(z/1.5,1)*(g.shape[0]-1),np.mod(x/1.5,1)*(g.shape[1]-1)],order=1,mode='wrap')
 u=.8*x-.6*z+.37*1.5;w=.6*x+.8*z+.23*1.5
 b=map_coordinates(g,[np.mod(w/1.5,1)*(g.shape[0]-1),np.mod(u/1.5,1)*(g.shape[1]-1)],order=1,mode='wrap')
 t=.5+.35*np.sin(x*.237+z*.13)*np.cos(z*.211-x*.09)
 return (a*(1-t)+b*t-.48)*mat['height_amplitude_m']
edge=sm(np.minimum.reduce([X-xmin,xmax-X,Z-zmin,zmax-Z])/3.)
dry=sm((base-level-.35)/1.4)
anchor=sm(np.hypot((X-xmin)/delta-np.round((X-xmin)/delta),(Z-zmin)/delta-np.round((Z-zmin)/delta))*delta/.55)
rng=np.random.default_rng(24024);rough=gaussian_filter(rng.normal(size=base.shape),3.0);rough/=max(1e-8,rough.std())
viewFade=sm(np.hypot(X+8816.325,np.maximum(0,np.abs(Z+329.0303)-2.3)) / 2.)
viewFade=np.where(np.hypot(X+8816.325,np.maximum(0,np.abs(Z+329.0303)-2.3))<.65,0,viewFade)
relief=(grit(X,Z)+.065*np.clip(rough,-2.5,2.5))*edge*dry*anchor*viewFade
Y=base+relief
assert np.max(abs(relief[base<level+.35]))==0
# Preserve exact original 4.218m anchors and source perimeter; terrain under
# the original modeled water remains geometrically unchanged.
assert np.max(abs(relief[::sub,::sub]))<1e-6
dy,dx=np.gradient(Y,step);N=np.stack([-dx,np.ones_like(dx),-dy],axis=-1);N/=np.linalg.norm(N,axis=-1,keepdims=True)
oldN=np.stack([sample(oldNormals[:,:,k],X,Z,delta) for k in range(3)],axis=-1);mix=edge*dry
N=oldN*(1-mix[...,None])+N*mix[...,None];N/=np.linalg.norm(N,axis=-1,keepdims=True)
grid=np.full((h,w),-1,np.int64);nv=[];nf=[]
for j in range(h):
 for i in range(w):
  if j in (0,h-1) or i in (0,w-1):
   if j%sub==0 and i%sub==0:grid[j,i]=ids[j//sub,i//sub]
   continue
  grid[j,i]=old_count+len(nv);nv.append([X[j,i],Y[j,i],Z[j,i],*N[j,i],shade[j,i],.88*edge[j,i]*dry[j,i]])
def emit(*a):nf.append(a)
for j in range(1,h-2):
 for i in range(1,w-2):
  a,b,c,e=grid[j,i],grid[j,i+1],grid[j+1,i],grid[j+1,i+1];emit(a,c,b);emit(b,c,e)
for i in range(0,w-1,sub):
 a=grid[0,i];b=grid[0,i+sub];u=max(i,1);t=min(i+sub,w-2)
 for k in range(u,t):emit(a,grid[1,k],grid[1,k+1])
 emit(a,grid[1,t],b)
 a=grid[h-1,i];b=grid[h-1,i+sub]
 for k in range(u,t):emit(a,grid[h-2,k+1],grid[h-2,k])
 emit(a,b,grid[h-2,t])
for j in range(0,h-1,sub):
 a=grid[j,0];b=grid[j+sub,0];u=max(j,1);t=min(j+sub,h-2)
 for k in range(u,t):emit(a,grid[k+1,1],grid[k,1])
 emit(a,b,grid[t,1])
 a=grid[j,w-1];b=grid[j+sub,w-1]
 for k in range(u,t):emit(a,grid[k,w-2],grid[k+1,w-2])
 emit(a,grid[t,w-2],b)
nf=np.asarray(nf,np.uint32);nv=np.asarray(nv,np.float32);keep=~inside[groundf].all(axis=1)
assert (~keep).sum()==2*nx*ny,int((~keep).sum())
def boundary(f):
 e=np.sort(np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),axis=1);u,c=np.unique(e,axis=0,return_counts=True);assert c.max()<=2;return u[c==1]
assert np.array_equal(boundary(nf),boundary(groundf[~keep]))
allv=np.vstack([v,nv]);allc=np.vstack([cl,np.zeros((len(nv),4),'u1')]);ground=np.vstack([groundf[keep],nf])
# Source scan decoding exact normalized generic source vertices/normals.
scans=json.loads((p/'data/moraine-rock-scans.json').read_text())
def pack(name,lod):
 q=scans[name]['lods'][lod];read=lambda k,dt:np.frombuffer(base64.b64decode(q[k]['b64']),dt)
 return read('position','<f4').reshape(-1,3),read('normal','<f4').reshape(-1,3),read('color_ao','u1').reshape(-1,4),read('indices','<u2').reshape(-1,3),q['height']
models={(n,k):pack(n,k) for n in ['rock_07','rock_09','stone_01'] for k in ['fine','medium','coarse']}
camera=np.array([-8816.325,-329.0303])
# Fictional bounded bank rocks; varied angular sizes and irregular groups.
# No individual stone positions or surface accessibility are measured.
rockv=[];rockc=[];rockf=[];stats=[];placed=[]
def terrain(x,z):return sample(Y,x,z,step)
def unit(v):return np.asarray(v)/max(np.linalg.norm(v),1e-10)
for i in range(2400):
 x=rng.uniform(xmin+2,xmax-2);z=rng.uniform(zmin+2,zmax-2);dist=float(np.linalg.norm(np.array([x,z])-camera))
 if dist<2.0 or dist>38.:continue
 y=float(terrain(x,z))
 if y<level+.35:continue
 # Irregular lithic clusters, source texture carries finer pebble grain.
 density=.5+.33*math.sin(x*.37+z*.14)*math.cos(z*.29-x*.11)
 if rng.random()>density:continue
 rad=.055+float(rng.random())**3.0*.58
 if i%13==0:rad=.45+float(rng.random())*.48
 if i%31==0:rad=.8+float(rng.random())*.45
 if dist<2.+rad or x-rad<xmin+.3 or x+rad>xmax-.3 or z-rad<zmin+.3 or z+rad>zmax-.3:continue
 if any(math.hypot(x-a,z-b)<.81*(rad+c) for a,b,c in placed):continue
 eps=max(.15,rad*.7);gx=float(terrain(x+eps,z)-terrain(x-eps,z))/(2*eps);gz=float(terrain(x,z+eps)-terrain(x,z-eps))/(2*eps)
 if math.hypot(gx,gz)>1.0:continue
 name=['rock_07','rock_09','stone_01'][int(rng.integers(0,3))]
 angular=rad/math.hypot(dist,1.65);lod='fine' if angular>.055 else 'medium' if angular>.025 else 'coarse'
 a,n,color,idx,height=models[name,lod];phase=rng.uniform(0,2*math.pi);ca,sa=math.cos(phase),math.sin(phase)
 Ydir=unit([-gx,1,-gz]);Xdir=unit([ca,gx*ca+gz*sa,sa]);Zdir=unit(np.cross(Xdir,Ydir));basis=np.stack([Xdir,Ydir,Zdir],axis=1);sc=np.array([rad,rad*np.clip(height,.32,1.0)/height,rad*rng.uniform(.88,1.17)])
 xyz=(a*sc)@basis.T+np.array([x,0,z]);bn=a[:,1]<height*.22
 if not bn.any():continue
 contact=terrain(xyz[bn,0],xyz[bn,2])-xyz[bn,1];baseY=contact.max()-rad*.18;xyz[:,1]+=baseY
 gap=xyz[bn,1]-terrain(xyz[bn,0],xyz[bn,2]);embedded=int((gap<=0).sum());assert embedded
 if xyz[:,1].min()<level+.03:continue
 nn=(n/sc)@basis.T;nn/=np.linalg.norm(nn,axis=1,keepdims=True)
 off=len(allv)+sum(len(q) for q in rockv);rockv.append(np.column_stack([xyz,nn,np.full(len(xyz),float(sample(D,x,z,delta))),np.ones(len(xyz))]).astype(np.float32));rockc.append(color);rockf.append(idx.astype(np.uint32)+off);placed.append((x,z,rad));stats.append({'model':name,'lod':lod,'radius_m':rad,'embedded_vertices':embedded,'max_gap_m':float(gap.max()),'min_gap_m':float(gap.min())})
 if len(placed)>=330:break
rv=np.vstack(rockv);rf=np.vstack(rockf);allv=np.vstack([allv,rv]);allc=np.vstack([allc,np.vstack(rockc)]);outground=np.vstack([ground,rf]);out=np.vstack([outground,waterf])
assert np.array_equal(out[-len(waterf):],waterf) and np.array_equal(v,allv[:len(v)])
# Same virtual eye pose applied to plain CP021 and refined candidate. Use
# exact candidate ground height and verify prior difference is very small.
wv=v[np.unique(waterf),:];center=wv[:,[0,2]].mean(axis=0)
views=[]
for move in [0.,2.,-2.]:
 x,z=camera+[0.,move];y=float(terrain(x,z));old=float(sample(H,x,z,delta))
 views.append({'x':float(x),'z':float(z),'eye':y+1.65,'baseline_ground_delta_m':y-old,'yaw':math.atan2(center[0]-x,-(center[1]-z)),'pitch':.01,'vfov':63,'translated_m':abs(move),'virtual_only':True})
allv.astype('<f4').tofile(p/'cp024-shore-vb.bin');out.astype('<u4').tofile(p/'cp024-shore-idx.bin');allc.tofile(p/'cp024-shore-color.bin')
# Save compact geometry-derived local surface for shadow calculation.
np.savez_compressed(p/'cp024-shore-height.npz',Y=Y,xmin=xmin,zmin=zmin,step=step,level=level)
report={'extent_m':[xmax-xmin,zmax-zmin],'mesh_step_m':step,'matching_boundary_edges':len(boundary(nf)),'original_source_patch_triangles_replaced':int((~keep).sum()),'refined_ground_triangles':len(nf),'added_scan_instances':len(stats),'scan_triangles':len(rf),'scan_contact_all_embedded':all(t['embedded_vertices']>0 for t in stats),'scan_max_gap_m':max(t['max_gap_m'] for t in stats),'scan_min_gap_m':min(t['min_gap_m'] for t in stats),'max_dry_microrelief_m':float(np.max(abs(relief))),'unchanged_water_triangle_count':len(waterf),'water_vertices_and_indices_exact':True,'terrain_index_count':outground.size,'water_index_count':waterf.size,'baseline_terrain_index_count':groundf.size,'baseline_water_index_count':waterf.size,'new_vertex_count':len(allv)-len(v),'ground_bounds':[xmin,zmin,xmax,zmax],'rock_first_triangle':len(ground),'rock_triangles':len(rf),'estimated_water_surface_m':lake['estimated_water_surface_m'],'views':views,'source_scope':'Dated CP021 optical footprint/estimated basin. All near bank sub-source geometry and generic scan placement inferred. No current conditions or real access.'}
(p/'data/cp024-shore-report.json').write_text(json.dumps(report,indent=2)+'\n');print(report)
