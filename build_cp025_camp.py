#!/usr/bin/env python3
"""Fictional seasonal scenic cloth/stone forms, anchored to real source
terrain. NOT a surveyed camp layout or operational shelter/route guidance."""
import json,base64,hashlib,math
from pathlib import Path
import numpy as np
from scipy.ndimage import gaussian_filter,map_coordinates
p=Path(__file__).parent;v=np.fromfile(p/'mesh-vb.bin','<f4').reshape(-1,8);faces=np.fromfile(p/'mesh-idx.bin','<u4').reshape(-1,3);colors=np.fromfile(p/'scan-color.bin','u1').reshape(-1,4)
s=33.74669813433422;o=511;c0,c1,r0,r1=313.5,317.5,471.,474.;delta=s/2;sub=32;nx=int((c1-c0)*2);ny=int((r1-r0)*2);step=delta/sub
x0,x1=(c0-o)*s,(c1-o)*s;z0,z1=(r0-o)*s,(r1-o)*s
C=v[:,0]/s+o;R=v[:,2]/s+o;act=np.zeros(len(v),bool);act[np.unique(faces)]=True;inside=act&(C>=c0-.002)&(C<=c1+.002)&(R>=r0-.002)&(R<=r1+.002)&(v[:,7]<.001)
ids={(int(round((R[i]-r0)*2)),int(round((C[i]-c0)*2))):int(i)for i in np.where(inside)[0] if abs((R[i]-r0)*2-round((R[i]-r0)*2))<.002 and abs((C[i]-c0)*2-round((C[i]-c0)*2))<.002}
H=np.array([[v[ids[j,i],1] for i in range(nx+1)]for j in range(ny+1)]);D=np.array([[v[ids[j,i],6] for i in range(nx+1)]for j in range(ny+1)]);ON=np.array([[v[ids[j,i],3:6] for i in range(nx+1)]for j in range(ny+1)])
def sample(A,x,z,q):
 u=np.clip((np.asarray(x)-x0)/q,0,A.shape[1]-1-1e-8);w=np.clip((np.asarray(z)-z0)/q,0,A.shape[0]-1-1e-8);i=u.astype(int);j=w.astype(int);a=u-i;b=w-j
 return np.where(a+b<=1,(1-a-b)*A[j,i]+a*A[j,i+1]+b*A[j+1,i],(a+b-1)*A[j+1,i+1]+(1-a)*A[j+1,i]+(1-b)*A[j,i+1])
def sm(x):x=np.clip(x,0,1);return x*x*(3-2*x)
def unit(q):return np.asarray(q)/np.maximum(np.linalg.norm(q,axis=-1,keepdims=True),1e-9)
w,h=nx*sub+1,ny*sub+1;X,Z=np.meshgrid(x0+np.arange(w)*step,z0+np.arange(h)*step);base=sample(H,X,Z,delta);shade=sample(D,X,Z,delta)
rng=np.random.default_rng(25025)
camera=np.array([(314.25-o)*s,(472.5-o)*s]);yaw=1.23;F=np.array([np.sin(yaw),-np.cos(yaw)]);right=np.array([np.cos(yaw),np.sin(yaw)])
# Date-informed visually dark rubble, no actual terrain lithology or
# exact glacial debris geometry. Source anchors and old perimeter exact.
q=json.loads((p/'data/grit-material.json').read_text());hg=q['height'];G=np.frombuffer(base64.b64decode(hg['b64']),np.uint8).reshape(hg['height'],hg['width']).astype(float)/255
grain=map_coordinates(G,[np.mod(Z/1.5,1)*(G.shape[0]-1),np.mod(X/1.5,1)*(G.shape[1]-1)],order=1,mode='wrap')-.48
rough=gaussian_filter(rng.normal(size=(h,w)),3.1);rough/=max(rough.std(),1e-8);broad=gaussian_filter(rng.normal(size=(h,w)),8.0);broad/=max(broad.std(),1e-8)
edge=sm(np.minimum.reduce([X-x0,x1-X,Z-z0,z1-Z])/7.);anchor=sm(np.hypot((X-x0)/delta-np.round((X-x0)/delta),(Z-z0)/delta-np.round((Z-z0)/delta))*delta/1.0)
clear=sm(np.hypot(X-camera[0],np.maximum(0,np.abs(Z-camera[1])-3))/1.8)
relief=(grain*q['height_amplitude_m'] + .115*np.clip(rough,-2,2)+.10*np.clip(broad,-2,2))*edge*anchor*clear
Y=base+relief;assert np.max(abs(relief[::sub,::sub]))<1e-6
gy,gx=np.gradient(Y,step);N=unit(np.stack([-gx,np.ones_like(gx),-gy],axis=-1));oldN=np.stack([sample(ON[:,:,k],X,Z,delta)for k in range(3)],axis=-1);N=unit(N*edge[...,None]+oldN*(1-edge[...,None]))
# Exact shared source perimeter using fine-strip fans.
grid=np.full((h,w),-1,np.int64);nv=[];nf=[]
for j in range(h):
 for i in range(w):
  if j in (0,h-1) or i in (0,w-1):
   if j%sub==0 and i%sub==0:grid[j,i]=ids[j//sub,i//sub]
   continue
  grid[j,i]=len(v)+len(nv);nv.append([X[j,i],Y[j,i],Z[j,i],*N[j,i],shade[j,i],.88*edge[j,i]])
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
nf=np.asarray(nf,np.uint32);nv=np.asarray(nv,np.float32);removed=inside[faces].all(axis=1);assert removed.sum()==2*nx*ny
def boundary(f):
 e=np.sort(np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),axis=1);u,n=np.unique(e,axis=0,return_counts=True);assert n.max()<=2;return u[n==1]
assert np.array_equal(boundary(nf),boundary(faces[removed]));groundf=np.vstack([faces[~removed],nf]);allv=np.vstack([v,nv]);allc=np.vstack([colors,np.zeros((len(nv),4),'u1')])
def terrain(x,z):return sample(Y,x,z,step)
# Dated photographs show warm yellows/oranges, occasional blue/green,
# varied curved shells and groupings. Art-directed approximate local
# composition only; do not infer actual camp occupancy/layout.
tents=[]
for k in range(1200):
 # Several irregular groups in the source-grounded scenic patch,
 # including nearby context and farther clustered shapes.
 forward=float(rng.uniform(6,89));side=float(rng.normal(3,18))
 pos=camera+F*forward+right*side;x,z=pos
 if x<x0+5 or x>x1-5 or z<z0+5 or z>z1-5:continue
 large=k%13==0
 rx=float(rng.uniform(2.1,3.1) if large else rng.uniform(.96,1.43));rz=float(rng.uniform(2.5,4.4) if large else rng.uniform(1.15,1.83));rh=float(rng.uniform(1.8,2.65) if large else rng.uniform(1.06,1.52));rad=max(rx,rz)
 if any(np.hypot(x-a['x'],z-a['z'])<.80*(rad+a['radius'])+.35 for a in tents):continue
 if np.hypot(x-camera[0],z-camera[1])<rad+3.2:continue
 theta=float(rng.uniform(0,2*np.pi));ca,sa=np.cos(theta),np.sin(theta);corners=np.array([[x+ca*rx,z+sa*rx],[x-ca*rx,z-sa*rx],[x-sa*rz,z+ca*rz],[x+sa*rz,z-ca*rz]])
 hh=terrain(corners[:,0],corners[:,1]);
 if np.ptp(hh)>.85:continue
 palette=np.array([[244,175,25],[241,136,27],[239,189,37],[219,88,34],[213,180,75],[54,104,150],[105,135,71],[127,133,140]])
 ci=int(rng.choice(len(palette),p=[.30,.21,.18,.09,.06,.07,.05,.04]));color=palette[ci].astype(float)/255.
 tents.append({'x':float(x),'z':float(z),'rx':rx,'rz':rz,'height':rh,'radius':rad,'angle':theta,'color_srgb':color.tolist(),'larger_visual_form':large,'panel_count':6 if large else int(rng.choice([6,8,10]))})
 if len(tents)>=50:break
assert len(tents)>=30
# Real generic scanned rock models; physical contact and visual grouping.
data=json.loads((p/'data/moraine-rock-scans.json').read_text())
def unpack(name,lod):
 q=data[name]['lods'][lod];read=lambda k,dt:np.frombuffer(base64.b64decode(q[k]['b64']),dt)
 return read('position','<f4').reshape(-1,3),read('normal','<f4').reshape(-1,3),read('color_ao','u1').reshape(-1,4),read('indices','<u2').reshape(-1,3),q['height']
models={(n,k):unpack(n,k)for n in ['rock_07','rock_09','stone_01']for k in ['fine','medium','coarse']};rv=[];rc=[];rf=[];rocks=[];contact=[];current=len(allv)
for i in range(5500):
 x=float(rng.uniform(x0+2,x1-2));z=float(rng.uniform(z0+2,z1-2));dist=float(np.hypot(x-camera[0],z-camera[1]))
 if dist>65 or dist<1.7:continue
 rad=.045+float(rng.random())**3*.58
 if i%13==0:rad=.45+float(rng.random())*.65
 if i%47==0:rad=.85+float(rng.random())*.48
 if any(np.hypot(x-t['x'],z-t['z'])<t['radius']*.93+rad for t in tents):continue
 if dist<1.6+rad or any(np.hypot(x-a,z-b)<.86*(rad+c)for a,b,c in rocks):continue
 e=max(.16,rad*.7);gx=float(terrain(x+e,z)-terrain(x-e,z))/(2*e);gz=float(terrain(x,z+e)-terrain(x,z-e))/(2*e)
 if np.hypot(gx,gz)>1.0:continue
 name=['rock_07','rock_09','stone_01'][int(rng.integers(3))];angular=rad/np.hypot(dist,1.65);lod='fine' if angular>.050 else 'medium' if angular>.022 else 'coarse';a,n,col,idx,height=models[name,lod]
 angle=rng.uniform(0,2*np.pi);ca,sa=np.cos(angle),np.sin(angle);yd=unit([-gx,1,-gz]);xd=unit([ca,gx*ca+gz*sa,sa]);zd=unit(np.cross(xd,yd));basis=np.stack([xd,yd,zd],axis=1);sc=np.array([rad,rad*np.clip(height,.33,1.)/height,rad*rng.uniform(.88,1.12)])
 xyz=(a*sc)@basis.T+np.array([x,0,z]);low=a[:,1]<height*.22
 if not low.any():continue
 xyz[:,1]+=np.max(terrain(xyz[low,0],xyz[low,2])-xyz[low,1])-rad*.19
 gap=xyz[low,1]-terrain(xyz[low,0],xyz[low,2]);assert (gap<=0).any()
 nn=unit((n/sc)@basis.T);ss=float(sample(D,x,z,delta));rv.append(np.column_stack([xyz,nn,np.full(len(xyz),ss),np.ones(len(xyz))]).astype(np.float32));rc.append(col);rf.append(idx.astype(np.uint32)+current);current+=len(xyz);rocks.append((x,z,rad));contact.append(float(gap.max()))
 if len(rocks)>=440:break
allv=np.vstack([allv,np.vstack(rv)]);allc=np.vstack([allc,np.vstack(rc)]);rf=np.vstack(rf);rock_first=len(groundf);outground=np.vstack([groundf,rf])
# Curved physically panelled visual shells. No real tent manufacturing,
# field setup or camp-placement instructions: artwork dimensions only.
tv=[];tc=[];tf=[];offset=len(allv);num_seam=0;min_ground_gap=1e10;max_ground_gap=-1e10
def add_mesh(pos,idx,col,kind,sh,normal=None):
 global offset
 pos=np.asarray(pos,float);idx=np.asarray(idx,np.uint32)
 if normal is None:
  n=np.zeros_like(pos);a=pos[idx[:,1]]-pos[idx[:,0]];b=pos[idx[:,2]]-pos[idx[:,0]];fn=np.cross(a,b)
  for k in range(3):np.add.at(n,idx[:,k],fn)
  n=unit(n)
 else:n=unit(normal)
 ss=np.full(len(pos),sh);tv.append(np.column_stack([pos,n,ss,np.full(len(pos),kind)]).astype(np.float32))
 col=np.asarray(col,float);col=np.broadcast_to(col,(len(pos),3));tc.append(np.column_stack([np.round(np.clip(col,0,1)*255).astype(np.uint8),np.full(len(pos),240,'u1')]));tf.append(idx+offset);offset+=len(pos)
for k,t in enumerate(tents):
 x,z=t['x'],t['z'];rx,rz,rh=t['rx'],t['rz'],t['height'];ca,sa=np.cos(t['angle']),np.sin(t['angle']);pan=t['panel_count'];col=np.array(t['color_srgb'])**2.2;sh=float(sample(D,x,z,delta));floor=float(terrain(x,z))+.03
 def shell(theta,e,raise_by=0.):
  theta=np.asarray(theta);e=np.asarray(e)
  # Flattened lower side, slightly sagging cloth panels and fine hem folds
  q=np.maximum(0,np.cos(e))**.83;panel=.017*(1.-np.cos(theta*pan))*.5*np.sin(2*e)
  wrinkle=.020*np.sin(13*theta+5*e+k)*np.exp(-4.5*e)+.008*np.sin(27*theta-14*e+k)*np.sin(2*e)
  radius=q*(1-panel)+wrinkle;u=rx*radius*np.cos(theta);w=rz*radius*np.sin(theta)
  xx=x+ca*u-sa*w;zz=z+sa*u+ca*w
  # Ground-conforming lowest skirt; model body rises toward source center.
  skirt=terrain(xx,zz);y=skirt*(1-np.sin(e)**.75)+(floor+rh*(np.sin(e)**.87))*np.sin(e)**.75
  # Restore full rise at the lower half while keeping the skirt contact.
  y+=rh*np.sin(e)**.87*(1-np.sin(e)**.75)
  y+=raise_by*np.sin(e);xx+=raise_by*np.cos(theta)*np.cos(e);zz+=raise_by*np.sin(theta)*np.cos(e)
  return np.stack([xx,y,zz],axis=-1)
 ns=72 if t['larger_visual_form'] else 56;nr=20
 th=np.arange(ns)*2*np.pi/ns;el=np.linspace(0,np.pi/2-.025,nr)
 T,E=np.meshgrid(th,el);pos=shell(T,E).reshape(-1,3);basepos=pos[:ns];g=basepos[:,1]-terrain(basepos[:,0],basepos[:,2]);min_ground_gap=min(min_ground_gap,float(g.min()));max_ground_gap=max(max_ground_gap,float(g.max()))
 apex=shell(np.array([0.]),np.array([np.pi/2]));pos=np.vstack([pos,apex]);idx=[]
 for j in range(nr-1):
  for i in range(ns):
   a=j*ns+i;b=j*ns+(i+1)%ns;c=(j+1)*ns+i;d=(j+1)*ns+(i+1)%ns
   idx.extend([(a,c,b),(b,c,d)])
 for i in range(ns):idx.append(((nr-1)*ns+i,len(pos)-1,(nr-1)*ns+(i+1)%ns))
 idx=np.asarray(idx);# outward normal check for face orientation
 normal=np.zeros_like(pos);FN=np.cross(pos[idx[:,1]]-pos[idx[:,0]],pos[idx[:,2]]-pos[idx[:,0]])
 for j in range(3):np.add.at(normal,idx[:,j],FN)
 # correct direction if radial consistency reversed
 radial=pos-np.array([x,floor,z]);sgn=np.sum(normal*radial);normal=unit(normal)*(1 if sgn>=0 else -1)
 # Door and lower skirt fabric panel variation; no brand signage.
 door_delta=np.abs(np.arctan2(np.sin(T-.12),np.cos(T-.12)));door=(door_delta<(.56*(1-np.sin(E)**1.6)+.08))&(E<1.1)
 shadepanel=1.-.10*(1-np.cos(T*pan))*.5-.06*np.sin(T*pan+E*2)**2
 cc=col*shadepanel[...,None];cc=np.where(door[...,None],col*.65,cc);cc[0]*=.15;cc[1]*=.55
 ccol=np.vstack([cc.reshape(-1,3),col])
 add_mesh(pos,idx,ccol,4,sh,normal)
 # Actual geometric curved seams/piping: narrow raised fabric bands
 # conform to the same curved shell, no procedural line art in screen space.
 for angle in np.arange(pan)*2*np.pi/pan:
  e=np.linspace(.025,1.48,30);wth=.009/max(.7,min(rx,rz));q0=shell(np.full(len(e),angle-wth),e,.009);q1=shell(np.full(len(e),angle+wth),e,.009);pp=np.stack([q0,q1],axis=1).reshape(-1,3);ff=[]
  for j in range(len(e)-1):ff.extend([(2*j,2*j+2,2*j+1),(2*j+1,2*j+2,2*j+3)])
  norm2=unit(pp-np.array([x,floor,z]));add_mesh(pp,ff,col*.30,5,sh,norm2);num_seam+=1
 # Dark border at hem as curved ribbon on actual ground.
 th=np.arange(ns)*2*np.pi/ns;q0=shell(th,np.full(ns,.018),.008);q1=shell(th,np.full(ns,.07),.008);pp=np.stack([q0,q1],axis=1).reshape(-1,3);ff=[]
 for j in range(ns):i=(j+1)%ns;ff.extend([(2*j,2*i,2*j+1),(2*j+1,2*i,2*i+1)])
 add_mesh(pp,ff,np.array([.024,.027,.032]),5,sh,unit(pp-np.array([x,floor,z])))
# Geometry source and selected palette separate from old scene; existing
# indices/vertices never touched.
tentf=np.vstack(tf);allv=np.vstack([allv,np.vstack(tv)]);allc=np.vstack([allc,np.vstack(tc)]);out=np.vstack([outground,tentf])
assert np.array_equal(allv[:len(v)],v)
assert abs(min_ground_gap)<1e-7 and abs(max_ground_gap)<1e-7
views=[]
for d in [0.,2.,-2.]:
 x,z=camera+right*d;g=float(terrain(x,z));old=float(sample(H,x,z,delta));views.append({'x':float(x),'z':float(z),'eye':g+1.65,'baseline_ground_delta_m':g-old,'yaw':yaw,'pitch':.04,'vfov':62.,'translated_m':abs(d),'virtual_scenic_only':True})
# Same scene source no tent/rock route, one close check of cloth forms.
allv.astype('<f4').tofile(p/'cp025-camp-vb.bin');out.astype('<u4').tofile(p/'cp025-camp-idx.bin');allc.tofile(p/'cp025-camp-color.bin')
np.savez_compressed(p/'cp025-camp-height.npz',Y=Y,xmin=x0,zmin=z0,step=step)
report={'regional_source_photo':'McKay Savage 2007-05-10 licensed panorama regional geotag; visual region approximate only, no access claim','source_ground_extent_m':[x1-x0,z1-z0],'mesh_step_m':step,'removed_source_triangles':int(removed.sum()),'new_ground_triangles':len(nf),'matching_boundary_edges':len(boundary(nf)),'max_authored_relief_m':float(abs(relief).max()),'scan_instances':len(rocks),'scan_triangles':len(rf),'scan_contact_max_gap_m':float(max(contact)),'tent_visual_forms':len(tents),'larger_visual_forms':sum(t['larger_visual_form'] for t in tents),'curved_seam_ribbons':num_seam,'tent_triangles':len(tentf),'fabric_ground_contact_gap_m':[min_ground_gap,max_ground_gap],'new_vertices':len(allv)-len(v),'ground_index_count':outground.size,'fabric_index_count':tentf.size,'base_index_count':faces.size,'terrain_vertex_count':len(allv),'ground_bounds':[x0,z0,x1,z1],'rock_first_triangle':rock_first,'rock_triangles':len(rf),'tent_first_triangle':len(outground),'tents':tents,'views':views,'scope':'Generic seasonal scenery and artistic shape/placement, not real camp layout, operations, engineering specifications, access or current conditions. Existing modern terrain unchanged outside bounded scenery.'}
(p/'data/cp025-camp-report.json').write_text(json.dumps(report,indent=2)+'\n');print({k:v for k,v in report.items() if k!='tents'})
