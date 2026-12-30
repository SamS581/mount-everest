#!/usr/bin/env python3
"""Separate coarse dated-region far geography from verified official public
Terrarium tiles. Exact CP040 inner mesh, no current conditions or access route.
Optional local tangent curvature and source overlap diagnostics.
"""
from pathlib import Path
import json,hashlib,zipfile,io,sys
import numpy as np
from PIL import Image
p=Path(__file__).parent;d=p/'data';meta=json.load(open(d/'cp040-far-acquisition.json'))
archive=d/'cp040-far-tiles.zip';assert hashlib.sha256(archive.read_bytes()).hexdigest()=='efa16d9aabe33226df09ce940f20d3a35e23713f1981dbf82a72040f66966f0b'
coarse={}
with zipfile.ZipFile(archive) as z:
 for level in [9,8]:
  rows=[q for q in meta['tiles'] if q['z']==level];x0=min(q['x'] for q in rows);y0=min(q['y'] for q in rows);A=np.zeros((768,768),np.float32)
  assert len(rows)==9
  for q in rows:
   raw=z.read(q['name']);assert hashlib.sha256(raw).hexdigest()==q['sha256']
   im=np.asarray(Image.open(io.BytesIO(raw)),dtype=np.float32);assert im.shape==(256,256,3)
   H=im[:,:,0]*256.+im[:,:,1]+im[:,:,2]/256.-32768.
   i,j=q['x']-x0,q['y']-y0;A[j*256:(j+1)*256,i*256:(i+1)*256]=H
  coarse[level]=(A,x0,y0)
lod=json.load(open(d/'lod-report.json'));st=lod['step_m'];o=lod['origin_px'];bounds=json.load(open(d/'satellite-acquisition.json'))['grid']['bounds'];merc=(bounds[2]-bounds[0])/1024
WM0x=bounds[0]+(o+.5)*merc;WM0y=bounds[3]-(o+.5)*merc;L=20037508.342789244
def sample(level,x,z):
 A,tx,ty=coarse[level];size=2*L/2**level/256
 X=WM0x+np.asarray(x)/st*merc;Y=WM0y-np.asarray(z)/st*merc
 u=(X+L)/size-tx*256-.5;v=(L-Y)/size-ty*256-.5
 assert np.min(u)>=0 and np.max(u)<767 and np.min(v)>=0 and np.max(v)<767,(level,u.min(),u.max(),v.min(),v.max())
 i=np.floor(u).astype(np.int32);j=np.floor(v).astype(np.int32);a=u-i;b=v-j
 return (A[j,i]*(1-a)*(1-b)+A[j,i+1]*a*(1-b)+A[j+1,i]*(1-a)*b+A[j+1,i+1]*a*b)
def smooth(a,b,x):
 t=np.clip((x-a)/(b-a),0,1);return t*t*(3-2*t)
def source(x,z):
 rad=np.maximum(abs(x),abs(z));shape=np.shape(rad);a=np.asarray(x).ravel();b=np.asarray(z).ravel();r=rad.ravel()
 result=sample(8,a,b);use=r<88000
 if use.any():
  w=1-smooth(68000,88000,r[use]);result[use]=result[use]*(1-w)+sample(9,a[use],b[use])*w
 return result.reshape(shape)
base=json.load(open(d/'cp040-peak-native-mesh-report.json'))['mesh_hashes']
V=np.fromfile(p/'cp040-peak-native-vb.bin','<f4').reshape(-1,8);F=np.fromfile(p/'cp040-peak-native-idx.bin','<u4').reshape(-1,3);C=np.fromfile(p/'cp040-peak-native-color.bin',np.uint8).reshape(-1,4)
for k,A in [('vb',V),('idx',F),('color',C)]:assert hashlib.sha256(A.tobytes()).hexdigest()==base[k]
oldN=len(V);oldF=len(F)
xmin,xmax=float(V[:,0].min()),float(V[:,0].max());zmin,zmax=float(V[:,2].min()),float(V[:,2].max())
cx,cz=(xmin+xmax)*.5,(zmin+zmax)*.5;r0=(xmax-xmin)*.5;assert abs(r0-(zmax-zmin)*.5)<.01
# Actual shared perimeter indices, sorted per side; its topology, not a
# fabricated rectangle at almost matching coordinates. Each corner once.
def side(mask,axis,rev=False):
 ids=np.flatnonzero(mask);ids=ids[np.argsort(V[ids,axis])];return ids[::-1] if rev else ids
sides=[side(V[:,2]==zmin,0),side(V[:,0]==xmax,2),side(V[:,2]==zmax,0,True),side(V[:,0]==xmin,2,True)]
assert all(len(a)==256 for a in sides)
for i in range(4):assert sides[i][-1]==sides[(i+1)%4][0]
# Confirm that every actual perimeter edge occurs once in original topology.
perimeter=np.concatenate([a[:-1] for a in sides]);perim_edges=np.sort(np.stack([perimeter,np.roll(perimeter,-1)],-1),axis=1)
select=np.isin(F,perimeter).sum(axis=1)>=2;FF=F[select]
edges=np.sort(np.vstack([FF[:,[0,1]],FF[:,[1,2]],FF[:,[2,0]]]),axis=1)
u,cnt=np.unique(edges,axis=0,return_counts=True)
actual=u[np.isin(u[:,0],perimeter)&np.isin(u[:,1],perimeter)&(cnt==1)]
assert set(map(tuple,actual))==set(map(tuple,perim_edges))
oldY=V[perimeter,1].astype(float)+5000.;oldZ9=sample(9,V[perimeter,0],V[perimeter,2]);res=oldY-oldZ9
# Coarser overlap checks. Same terrain product, differing spatial support;
# not independent survey, don't fit a vertical datum. A source-bounded
# seam correction fades registered edge residual over 2.7km.
q=np.arange(-88000,88001,1080);X,Z=np.meshgrid(q,q);mask=(np.maximum(abs(X),abs(Z))>=68000)&(np.maximum(abs(X),abs(Z))<88000)
Delta=sample(9,X[mask],Z[mask])-sample(8,X[mask],Z[mask])
# Ring spacing increases at distance (coarse source support only).
def coords(r,n):
 t=np.linspace(0,1,n+1)
 return [np.stack([cx-r+2*r*t,np.full(n+1,cz-r)],-1),np.stack([np.full(n+1,cx+r),cz-r+2*r*t],-1),np.stack([cx+r-2*r*t,np.full(n+1,cz+r)],-1),np.stack([np.full(n+1,cx-r),cz+r-2*r*t],-1)]
# Approximate local tangent sag relative to origin. Smoothly activated
# outside the exact inner rectangle to preserve its old flat local coordinates.
# No curvature or global geodetic corrections to the original inner mesh.
EARTH_R=6371000.
def sag(x,z):
 radius=np.hypot(x-cx,z-cz);ring=np.maximum(abs(x-cx),abs(z-cz))
 return (radius*radius/(2*EARTH_R))*smooth(r0,r0+12000,ring)
ringSpec=[(r0,255)];rad=r0
while rad<150000:
 step=135 if len(ringSpec)==1 else 270 if rad<45000 else 540 if rad<90000 else 1080
 rad=min(150000,rad+step)
 n=255 if len(ringSpec)==1 else max(32,int(np.ceil(2*rad/(270 if rad<45000 else 540 if rad<90000 else 1080))))
 ringSpec.append((rad,n))
# Shared perimeter strips using exact ordered polyline parameter matching.
prior=sides;newV=[];newFaces=[];counts=[];nextId=oldN
for k,(r,n) in enumerate(ringSpec[1:],1):
 xy=coords(r,n);basecoords=coords(r0,n)
 prevN=len(prior[0])-1
 ns=[]
 for i in range(4):
  ids=np.arange(nextId+i*n,nextId+(i+1)*n,dtype=np.int64)
  ns.append(np.r_[ids,nextId+((i+1)%4)*n])
 # Add each unique corner/edge point exactly once. Approximate edge
 # correction from actual old-boundary heights interpolated at same side
 # parameter, decaying to zero after 2.7km.
 vertices=[]
 for i in range(4):
  P=xy[i][:-1];Q=basecoords[i][:-1];t=np.arange(n)/n
  h=source(P[:,0],P[:,1]);oldBoundary=np.interp(t,np.linspace(0,1,256),V[sides[i],1]+5000)
  lowBoundary=sample(9,Q[:,0],Q[:,1]);w=1-smooth(0,2700,r-r0);h+=w*(oldBoundary-lowBoundary)
  shade=np.interp(t,np.linspace(0,1,256),V[sides[i],6])*w+1-w
  row=np.zeros((n,8),np.float32);row[:,0]=P[:,0];row[:,1]=h-5000.;row[:,2]=P[:,1];row[:,4]=1.;row[:,6]=shade
  vertices.append(row)
 newV.append(np.vstack(vertices));nextId+=4*n
 # Stitch each pair of fractional sides with deterministic monotone
 # triangulation: no T-junctions, shared vertices at all corners.
 faces=[]
 for i in range(4):
  a,b=prior[i],ns[i];j=l=0
  while j<prevN or l<n:
   if l>=n or (j<prevN and (j+1)*n<=(l+1)*prevN):
    faces.append((int(a[j]),int(a[j+1]),int(b[l])));j+=1
   else:
    faces.append((int(a[j]),int(b[l+1]),int(b[l])));l+=1
 newFaces.append(np.asarray(faces,'<u4'));prior=ns
 counts.append({'outer_radius_m':r,'side_intervals':n,'added_triangles':len(faces)})
far=np.vstack(newV);faces=np.vstack(newFaces)
A=np.vstack([V,far]);T=A[faces,:3];cross=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]);flip=cross[:,1]<0
faces[flip]=faces[flip][:,[0,2,1]]
T=A[faces,:3];cross=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]);assert float(cross[:,1].min())>0
edges=np.sort(np.vstack([faces[:,[0,1]],faces[:,[1,2]],faces[:,[2,0]]]),axis=1);u,ct=np.unique(edges,axis=0,return_counts=True);assert ct.max()==2
outer=np.concatenate([a[:-1] for a in prior]);outer_edges=np.sort(np.stack([outer,np.roll(outer,-1)],-1),axis=1)
assert set(map(tuple,u[ct==1]))==set(map(tuple,np.vstack([perim_edges,outer_edges])))
col=np.vstack([C,np.zeros((len(far),4),np.uint8)]);fullF=np.vstack([F,faces])
assert np.array_equal(A[:oldN],V) and np.array_equal(fullF[:oldF],F) and np.array_equal(col[:oldN],C)
# Produce a flat geometry ablation and curved alternative with exact old
# vertex buffers. Recompute new vertices' normals from actual emitted geometry.
reports=[]
for label,curved in [('flat',False),('curved',True)]:
 vv=A.copy()
 if curved:vv[oldN:,1]-=sag(vv[oldN:,0],vv[oldN:,2]).astype(np.float32)
 T=vv[faces,:3];n=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]);assert n[:,1].min()>0
 acc=np.zeros((len(vv),3),np.float32)
 for j in range(3):np.add.at(acc,faces[:,j],n)
 new=np.arange(oldN,len(vv));assert np.min(np.linalg.norm(acc[new],axis=1))>0
 vv[new,3:6]=acc[new]/np.linalg.norm(acc[new],axis=1,keepdims=True)
 assert np.array_equal(vv[:oldN],V)
 hashes={}
 for k,B in [('vb',vv.astype('<f4')),('idx',fullF.astype('<u4')),('color',col)]:
  path=p/f'cp041-{label}-{k}.bin';B.tofile(path);hashes[k]=hashlib.sha256(path.read_bytes()).hexdigest()
 reports.append({'variant':label,'vertices':len(vv),'triangles':len(fullF),'base_geometry_exact':True,'curvature_max_drop_m':float(np.max(A[oldN:,1]-vv[oldN:,1])),'mesh_hashes':hashes})
# Validate far source coverage at both ends and source-native sample fidelity.
rep={'scope':'Separate optional terrain extension using open coarse dated-region source; original CP040 local geometry exact. Approximate local-tangent Earth curvature and atmospheric haze interpretation, no current terrain, actual summit or real route/access claims.',
 'source_levels':[9,8],'nominal_scene_spacing_m':[8*st,16*st],'source_data_not_native_survey':True,'inner_square_half_extent_m':r0,'outer_square_half_extent_m':ringSpec[-1][0],'outer_extent_width_m':2*ringSpec[-1][0],
 'source_overlap_boundary_z9_vs_exact_local':{'count':len(res),'median_m':float(np.median(res)),'MAE_m':float(abs(res).mean()),'p95_abs_m':float(np.percentile(abs(res),95))},
 'source_overlap_z9_z8':{'count':len(Delta),'median_m':float(np.median(Delta)),'MAE_m':float(abs(Delta).mean()),'p95_abs_m':float(np.percentile(abs(Delta),95)),'transition_square_radius_m':[68000,88000]},
 'relative_boundary_correction_fade_m':2700,'no_vertical_datum_conversion':True,'local_tangent_curvature':'sag≈r²/(2R), R=6371km, smooth activation over initial 12km beyond inner edge; original local geometry flat and exact; geographically approximate scene metric.',
 'rings':len(ringSpec)-1,'outer_added_vertices':len(far),'outer_added_triangles':len(faces),'exact_original_perimeter_edges':len(perim_edges),'outer_boundary_edges':len(outer_edges),'all_other_new_edge_counts_two':True,'min_projected_triangle_double_area_m2':float(cross[:,1].min()),'variants':reports}
(d/'cp041-far-mesh-report.json').write_text(json.dumps(rep,indent=2)+'\n');print(json.dumps(rep,indent=2),flush=True)
