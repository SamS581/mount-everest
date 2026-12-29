#!/usr/bin/env python3
"""Optional dated scenic-only basin mesh. Optical footprint measured; all bed,
water level, bank profile and local deformation inferred, not a survey."""
from pathlib import Path
import json,base64,math
import numpy as np
from scipy.ndimage import distance_transform_edt,map_coordinates,gaussian_filter,binary_dilation
p=Path(__file__).parent; q=json.loads((p/'data/cp021-pond-footprint.json').read_text())
v=np.fromfile(p/'mesh-vb.bin','<f4').reshape(-1,8);faces=np.fromfile(p/'mesh-idx.bin','<u4').reshape(-1,3);colors=np.fromfile(p/'scan-color.bin','u1').reshape(-1,4)
s=33.74669813433422; o=511; c0,c1,r0,r1=246,264,490,514;sub=8
cc=v[:,0]/s+o;rr=v[:,2]/s+o
inside=(cc>=c0-.001)&(cc<=c1+.001)&(rr>=r0-.001)&(rr<=r1+.001);native=inside&(abs(cc-np.rint(cc))<.001)&(abs(rr-np.rint(rr))<.001)
ids={(int(round(rr[i])),int(round(cc[i]))):int(i) for i in np.where(native)[0][::-1]}
H=np.array([[v[ids[r,c],1] for c in range(c0,c1+1)] for r in range(r0,r1+1)])
D=np.array([[v[ids[r,c],6] for c in range(c0,c1+1)] for r in range(r0,r1+1)])
def interpol(A,C,R):
 u=np.clip(C-c0,0,c1-c0);w=np.clip(R-r0,0,r1-r0);x=np.minimum(np.floor(u).astype(int),c1-c0-1);y=np.minimum(np.floor(w).astype(int),r1-r0-1);a=u-x;b=w-y
 return np.where(a+b<=1,(1-a-b)*A[y,x]+a*A[y,x+1]+b*A[y+1,x],(a+b-1)*A[y+1,x+1]+(1-a)*A[y+1,x]+(1-b)*A[y,x+1])
x0,y0,x1,y1=q['footprint_extent_pixels'];mask=np.frombuffer(base64.b64decode(q['mask_base64']),np.uint8).reshape(y1-y0,x1-x0).astype(bool)
sd=(distance_transform_edt(~mask)-distance_transform_edt(mask))*.3*s;sd=gaussian_filter(sd,.65)
Y,X=np.where(binary_dilation(mask)&~mask);bC=220+(X+x0+.5)*.3;bR=410+(Y+y0+.5)*.3
shore=interpol(H,bC,bR);level=float(np.median(shore));print('shore',np.percentile(shore,[0,10,50,90,100]),'level',level)
def signed(C,R):
 return map_coordinates(sd,[(R-410)/.3-.5-y0,(C-220)/.3-.5-x0],order=1,mode='constant',cval=100.)
def smooth(x):
 x=np.clip(x,0,1);return x*x*(3-2*x)
def local_height(C,R):
 base=interpol(H,C,R);dist=signed(C,R)
 # Explicit modeled bank profile and bounded basin. No depth evidence.
 target=level+np.where(dist<0,np.maximum(-3.5,dist*.12),np.minimum(8.,dist*.35))
 fade=(1-smooth((dist-7)/55))*smooth(np.minimum.reduce([C-c0,c1-C,R-r0,r1-R])*s/20)
 return base+(target-base)*fade
# native unchanged perimeter, fine interior. Preserve existing IDs on
# perimeter; coarse edge fans bridge interior fine subdivisions exactly.
w=(c1-c0)*sub+1;h=(r1-r0)*sub+1;C,R=np.meshgrid(c0+np.arange(w)/sub,r0+np.arange(h)/sub)
z=local_height(C,R);old=interpol(H,C,R);shade=interpol(D,C,R)
dy,dx=np.gradient(z,s/sub,s/sub);norm=np.stack([-dx,np.ones_like(z),-dy],axis=-1);norm/=np.linalg.norm(norm,axis=-1,keepdims=True)
newv=[];nf=[];grid=np.full((h,w),-1,np.int64)
for j in range(h):
 for i in range(w):
  border=j in (0,h-1) or i in (0,w-1)
  if border:
   if j%sub==0 and i%sub==0:grid[j,i]=ids[(r0+j//sub,c0+i//sub)]
   continue
  grid[j,i]=len(v)+len(newv);newv.append([(C[j,i]-o)*s,z[j,i],(R[j,i]-o)*s,*norm[j,i],shade[j,i],0.])
def emit(*pts):nf.append(pts)
# Inner regular triangles.
for j in range(1,h-2):
 for i in range(1,w-2):
  a,b,c,d=grid[j,i],grid[j,i+1],grid[j+1,i],grid[j+1,i+1];emit(a,c,b);emit(b,c,d)
# Edge strips: one native outer edge and fine inner poly edge. Corner
# diagonal splits the two strips; inner corners shared.
for i in range(0,w-1,sub):
 a=grid[0,i];b=grid[0,i+sub];u=max(i,1);t=min(i+sub,w-2)
 emit(a,grid[1,u],b) if u==t else None
 for k in range(u,t):emit(a,grid[1,k],grid[1,k+1])
 emit(a,grid[1,t],b) if t>u else None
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
# Fix strip junctions at every native boundary breakpoint: the previous
# fan ends at the same inner vertex as the next, leaving no gaps.
# Corner strip overlap boundary diagonal shared by both strips.
newv=np.asarray(newv,np.float32);allv=np.vstack((v,newv));nf=np.asarray(nf,np.uint32)
assert (nf>=0).all()
# Rect replacement includes exactly fully contained original triangles.
removed=inside[faces].all(axis=1);assert removed.sum()==2*(c1-c0)*(r1-r0),int(removed.sum())
# Verify new mesh internal topology and exact perimeter against removed faces.
def boundary(f):
 e=np.sort(np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),axis=1);u,c=np.unique(e,axis=0,return_counts=True);assert c.max()<=2;return u[c==1]
assert np.array_equal(boundary(faces[removed]),boundary(nf))
# Water triangles exactly clip horizontal plane against local terrain
# triangles, only within signed water footprint. Bathymetry fabricated.
water=[];wf=[]
for tri in nf:
 a=allv[tri].astype(float);center=a.mean(axis=0);dist=float(signed(np.array([center[0]/s+o]),np.array([center[2]/s+o]))[0])
 if dist>12 or np.min(a[:,1])>=level:continue
 poly=[]
 for k in range(3):
  x=a[k];y=a[(k+1)%3];below=x[1]<=level;nextbelow=y[1]<=level
  if below:poly.append(x)
  if below!=nextbelow:poly.append(x+(y-x)*(level-x[1])/(y[1]-x[1]))
 off=len(allv)+len(water)
 for x in poly:water.append([x[0],level+.005,x[2],0.,1.,0.,1.,3.])
 for j in range(1,len(poly)-1):wf.append([off,off+j,off+j+1])
water=np.asarray(water,np.float32);wf=np.asarray(wf,np.uint32)
assert len(water)>100
allv=np.vstack([allv,water]);outf=np.vstack([faces[~removed],nf]);out=np.vstack([outf,wf]);allc=np.vstack([colors,np.zeros((len(newv)+len(water),4),'u1')])
# Select fictional visual vantage on dry bank, not route or safe access.
# Source lake centre and actual modeled ground height.
cent=np.array([(220+(np.where(mask)[1].mean()+x0+.5)*.3-o)*s,(410+(np.where(mask)[0].mean()+y0+.5)*.3-o)*s])
views=[]
for dx in [0.,2.,-2.]:
 # southern/eastern shoreline, look across the source-supported water.
 pos=np.array([-8778.359,-329.0303+dx]); C=pos[0]/s+o;R=pos[1]/s+o
 # exact interpolation on interior fine mesh
 u=(C-c0)*sub;j=(R-r0)*sub;i=int(u);k=int(j);a=u-i;b=j-k
 ys=z[k:k+2,i:i+2];ground=float((1-a-b)*ys[0,0]+a*ys[0,1]+b*ys[1,0] if a+b<=1 else (a+b-1)*ys[1,1]+(1-b)*ys[0,1]+(1-a)*ys[1,0])
 yaw=math.atan2(cent[0]-pos[0],-(cent[1]-pos[1]))
 views.append({'x':pos[0],'z':pos[1],'eye':ground+1.65,'yaw':yaw,'pitch':.16,'vfov':65,'translated_m':abs(dx),'source_virtual_only':True})
allv.astype('<f4').tofile(p/'lake-vb.bin');out.astype('<u4').tofile(p/'lake-idx.bin');allc.tofile(p/'lake-color.bin')
area=float(np.sum(abs(np.cross(allv[wf[:,1],:][:,[0,2]]-allv[wf[:,0],:][:,[0,2]],allv[wf[:,2],:][:,[0,2]]-allv[wf[:,0],:][:,[0,2]]))*.5))
report={'source_footprint_area_m2':q['approx_area_m2'],'modeled_water_area_m2':area,'estimated_water_surface_m':level+5000,'coarse_shore_m_percentiles':(np.percentile(shore,[0,10,50,90,100])+5000).tolist(),'max_inferred_elevation_change_m':float(np.abs(z-old).max()),'matched_boundary_edges':len(boundary(nf)),'removed_terrain_triangles':int(removed.sum()),'replacement_terrain_triangles':len(nf),'water_triangles':len(wf),'terrain_index_count':outf.size,'water_index_count':wf.size,'new_vertices':len(newv)+len(water),'views':views,'scope':'Dated optional visual interpretation only; bounded inferred basin, no surveyed bathymetry or actual access.'}
(p/'data/cp021-lake-mesh-report.json').write_text(json.dumps(report,indent=2)+'\n');print(report)
