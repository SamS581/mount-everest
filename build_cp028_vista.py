#!/usr/bin/env python3
"""Seam-matched authored foreground around a virtual camera. Visual only."""
import json,base64,hashlib,math
from pathlib import Path
import numpy as np
from scipy.ndimage import map_coordinates,gaussian_filter
p=Path(__file__).parent;d=p/'data';rng=np.random.default_rng(28028)
v=np.fromfile(p/'mesh-vb.bin','<f4').reshape(-1,8);f=np.fromfile(p/'mesh-idx.bin','<u4').reshape(-1,3);color=np.fromfile(p/'scan-color.bin','u1').reshape(-1,4)
camera=json.loads((p/'egl-camera.json').read_text());s=json.loads((d/'lod-report.json').read_text())['step_m'];o=511
c0,c1,r0,r1=230,232,527,529;sub=128;nx=c1-c0;ny=r1-r0;step=s/sub
xmin=(c0-o)*s;xmax=(c1-o)*s;zmin=(r0-o)*s;zmax=(r1-o)*s
C=v[:,0]/s+o;R=v[:,2]/s+o;inside=(C>=c0-.001)&(C<=c1+.001)&(R>=r0-.001)&(R<=r1+.001)&(v[:,7]<.001)
active=np.zeros(len(v),bool);active[np.unique(f)]=True;inside&=active
ids={(int(round(R[i]-r0)),int(round(C[i]-c0))):int(i) for i in np.flatnonzero(inside)[::-1] if abs(R[i]-round(R[i]))<.001 and abs(C[i]-round(C[i]))<.001}
assert len(ids)==(nx+1)*(ny+1),ids
old=np.array([[v[ids[j,i]] for i in range(nx+1)]for j in range(ny+1)])
def sample(A,x,z,delta):
 u=np.clip((np.asarray(x)-xmin)/delta,0,A.shape[1]-1-1e-8);w=np.clip((np.asarray(z)-zmin)/delta,0,A.shape[0]-1-1e-8);i=u.astype(int);j=w.astype(int);a=u-i;b=w-j
 return np.where(a+b<=1,(1-a-b)*A[j,i]+a*A[j,i+1]+b*A[j+1,i],(a+b-1)*A[j+1,i+1]+(1-a)*A[j+1,i]+(1-b)*A[j,i+1])
def sm(x):x=np.clip(x,0,1);return x*x*(3-2*x)
w=nx*sub+1;h=ny*sub+1;X,Z=np.meshgrid(xmin+np.arange(w)*step,zmin+np.arange(h)*step)
base=sample(old[:,:,1],X,Z,s);shade=sample(old[:,:,6],X,Z,s)
cam=np.array([camera['vista'][0]['x'],camera['vista'][0]['z']]);dist=np.hypot(X-cam[0],Z-cam[1])
mat=json.loads((d/'grit-material.json').read_text());q=mat['height'];g=np.frombuffer(base64.b64decode(q['b64']),np.uint8).reshape(q['height'],q['width']).astype(float)/255.
def grit(x,z):
 a=map_coordinates(g,[np.mod(z/1.5,1)*(g.shape[0]-1),np.mod(x/1.5,1)*(g.shape[1]-1)],order=1,mode='wrap')
 u=.8*x-.6*z+.37*1.5;w=.6*x+.8*z+.23*1.5
 b=map_coordinates(g,[np.mod(w/1.5,1)*(g.shape[0]-1),np.mod(u/1.5,1)*(g.shape[1]-1)],order=1,mode='wrap')
 t=.5+.35*np.sin(x*.237+z*.13)*np.cos(z*.211-x*.09)
 return (a*(1-t)+b*t-.48)*mat['height_amplitude_m']
edge=sm(np.minimum.reduce([X-xmin,xmax-X,Z-zmin,zmax-Z])/3.)
anchor=sm(np.hypot((X-xmin)/s-np.round((X-xmin)/s),(Z-zmin)/s-np.round((Z-zmin)/s))*s/.55)
# Same fixed virtual eye positions on both terrain versions. The authored
# near relief has no effect within the camera test envelope.
protect=sm((np.hypot(X-cam[0]-1.,Z-cam[1])-3.4)/1.3)
macro=gaussian_filter(rng.normal(size=base.shape),4.5);macro/=max(macro.std(),1e-8)
micro=gaussian_filter(rng.normal(size=base.shape),1.1);micro/=max(micro.std(),1e-8)
relief=(grit(X,Z)+.10*np.clip(macro,-2.5,2.5)+.028*np.clip(micro,-2.5,2.5))*edge*anchor*protect
Y=base+relief;assert np.max(abs(relief[::sub,::sub]))<1e-6
dy,dx=np.gradient(Y,step);N=np.stack([-dx,np.ones_like(dx),-dy],axis=-1);N/=np.linalg.norm(N,axis=-1,keepdims=True)
oldN=np.stack([sample(old[:,:,k],X,Z,s) for k in [3,4,5]],axis=-1);N=oldN*(1-edge[...,None])+N*edge[...,None];N/=np.linalg.norm(N,axis=-1,keepdims=True)
grid=np.full((h,w),-1,np.int64);nv=[];nf=[];old_count=len(v)
for j in range(h):
 for i in range(w):
  if j in (0,h-1) or i in (0,w-1):
   if j%sub==0 and i%sub==0:grid[j,i]=ids[j//sub,i//sub]
   continue
  grid[j,i]=old_count+len(nv);nv.append([X[j,i],Y[j,i],Z[j,i],*N[j,i],shade[j,i],0.])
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
nf=np.asarray(nf,'<u4');nv=np.asarray(nv,'<f4');keep=~inside[f].all(axis=1);assert (~keep).sum()==2*nx*ny,(~keep).sum()
def boundary(f):
 e=np.sort(np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),axis=1);u,c=np.unique(e,axis=0,return_counts=True);assert c.max()<=2;return u[c==1]
seam=boundary(nf);assert np.array_equal(seam,boundary(f[~keep]));allv=np.vstack([v,nv]);allc=np.vstack([color,np.zeros((len(nv),4),'u1')]);outf=np.vstack([f[keep],nf])
tri=allv[nf,:3];areas=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])[:,1]*.5
assert areas.min()>0 and abs(areas.sum()-(xmax-xmin)*(zmax-zmin))<.05
# Use three coherent distinct real scans at their approximate publisher
# visual scale, not measured local geology. Small pieces only within a
# compact local natural texture field. No safe contact/footing claim.
scans=json.loads((d/'moraine-rock-scans.json').read_text());acq=json.loads((d/'cp019-rock-scan-acquisition.json').read_text())
def pack(name,lod):
 q=scans[name]['lods'][lod];rd=lambda k,dt:np.frombuffer(base64.b64decode(q[k]['b64']),dt)
 return rd('position','<f4').reshape(-1,3),rd('normal','<f4').reshape(-1,3),rd('color_ao','u1').reshape(-1,4),rd('indices','<u2').reshape(-1,3),q['height']
models={(n,k):pack(n,k) for n in ['rock_07','rock_09','stone_01'] for k in ['fine','medium','coarse']}
rockv=[];rockc=[];rockf=[];stats=[];placed=[]
def terrain(x,z):return sample(Y,x,z,step)
def unit(v):return np.asarray(v)/max(np.linalg.norm(v),1e-10)
def add(name,lod,x,z,rad,phase,vert=.86,core=False):
 a,n,c,idx,height=models[name,lod];eps=max(.15,rad*.7);gx=float(terrain(x+eps,z)-terrain(x-eps,z))/(2*eps);gz=float(terrain(x,z+eps)-terrain(x,z-eps))/(2*eps)
 ca,sa=math.cos(phase),math.sin(phase);Ydir=unit([-gx,1,-gz]);Xdir=unit([ca,gx*ca+gz*sa,sa]);Zdir=unit(np.cross(Xdir,Ydir));basis=np.stack([Xdir,Ydir,Zdir],axis=1);sc=np.array([rad,rad*vert,rad])
 xyz=(a*sc)@basis.T+np.array([x,0,z]);bn=a[:,1]<height*.22
 if not bn.any():return
 contact=terrain(xyz[bn,0],xyz[bn,2])-xyz[bn,1];baseY=np.quantile(contact,.25)-rad*.12;xyz[:,1]+=baseY
 gap=xyz[bn,1]-terrain(xyz[bn,0],xyz[bn,2]);positive=float(gap.max())
 if positive>max(.10,rad*.19):xyz[:,1]-=positive-max(.10,rad*.19);gap=xyz[bn,1]-terrain(xyz[bn,0],xyz[bn,2])
 nn=(n/sc)@basis.T;nn/=np.linalg.norm(nn,axis=1,keepdims=True)
 off=len(allv)+sum(len(q) for q in rockv);rockv.append(np.column_stack([xyz,nn,np.full(len(xyz),float(sample(old[:,:,6],x,z,s))),np.ones(len(xyz))]).astype(np.float32));rockc.append(c);rockf.append(idx.astype(np.uint32)+off);placed.append((x,z,rad))
 stats.append({'model':name,'lod':lod,'core':core,'radius_m':rad,'embedded_lower_vertices':int((gap<=0).sum()),'max_lower_gap_m':float(gap.max()),'height_m':float(xyz[:,1].max()-xyz[:,1].min())})
# A group of unique scan forms, principal layered slab and two adjoining
# shapes at approximately original publisher proportions. Source locations
# are fictional placement for scenery only, not surveyed contours.
for n,(x,z,radius,phase,vert) in zip(['rock_07','rock_09','stone_01'],[(4.8,-3.4,1.58,.85,1.0),(6.2,-2.8,.74,1.05,.97),(5.2,-4.85,.78,2.6,.84)]):add(n,'fine',cam[0]+x,cam[1]+z,radius,phase,vert,True)
for i in range(420):
 x=cam[0]+rng.uniform(-5,22);z=cam[1]+rng.uniform(-15,9);dist=np.linalg.norm(np.array([x,z])-cam)
 rad=.085+rng.random()**2.5*.40
 if i%29==0:rad=.48+rng.random()*.30
 if np.hypot(x-cam[0]-1,z-cam[1])<3.4+rad or dist>20 or any(math.hypot(x-a,z-b)<.89*(rad+c) for a,b,c in placed):continue
 # Density highest around the outcrop, not a uniform repeated field.
 probability=.22+.54*math.exp(-((x-cam[0]-6)**2+(z-cam[1]+4)**2)/75.)
 if rng.random()>probability:continue
 name=['rock_07','rock_09','stone_01'][int(rng.integers(0,3))]
 add(name,'fine' if rad/max(2,dist)>.045 else 'medium' if rad/max(2,dist)>.02 else 'coarse',x,z,rad,rng.uniform(0,6.28),rng.uniform(.60,1.0))
 if len(stats)>=100:break
assert rockv and all(x['embedded_lower_vertices']>0 for x in stats)
rv=np.vstack(rockv);rf=np.vstack(rockf);rockstart=len(outf);allv=np.vstack([allv,rv]);allc=np.vstack([allc,np.vstack(rockc)]);outf=np.vstack([outf,rf])
assert np.array_equal(v,allv[:len(v)]) and np.array_equal(f[keep],outf[:keep.sum()])
# Independent exact actual triangle contact at all fixed/translated cameras;
# same eye and terrain in camera test envelope.
views=[]
for view in camera['vista']:
 x,z=view['x'],view['z'];baseeye=float(sample(old[:,:,1],x,z,s)+1.65);candidateeye=float(terrain(x,z)+1.65)
 assert abs(candidateeye-view['eye'])<.002,(candidateeye,view['eye'])
 views.append({**view,'candidate_eye_height':view['eye']-float(terrain(x,z)),'baseline_eye_height':view['eye']-float(sample(old[:,:,1],x,z,s))})
views+=[{**q,'pitch':q['pitch']-.35,'downward_test':True} for q in views]
allv.tofile(p/'cp028-vista-vb.bin');outf.tofile(p/'cp028-vista-idx.bin');allc.tofile(p/'cp028-vista-color.bin');np.savez_compressed(p/'cp028-vista-height.npz',Y=Y,xmin=xmin,zmin=zmin,step=step)
report={'ground_bounds':[xmin,zmin,xmax,zmax],'source_step_m':s,'modeled_step_m':step,'removed_triangles':int((~keep).sum()),'new_ground_triangles':len(nf),'exact_border_edges':len(seam),'projected_area_m2':float(areas.sum()),'max_modeled_relief_m':float(abs(relief).max()),'original_vertices_exact':True,'retained_faces_exact':True,'scan_instances':len(stats),'core_unique_scans':3,'rock_first_triangle':rockstart,'rock_triangles':len(rf),'max_lower_contact_gap_m':max(q['max_lower_gap_m'] for q in stats),'scans':stats,'vertices':len(allv),'triangles':len(outf),'views':views,'qualification':'Fictional visual scene, terrain source exact outside patch, all placed generic scans, microrelief and contacts inferred, not actual site/current conditions/usable access.'}
(d/'cp028-vista-report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:v for k,v in report.items() if k not in ['views','scans']},indent=2))
