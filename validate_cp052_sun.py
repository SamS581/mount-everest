#!/usr/bin/env python3
"""Held exact triangle-ray checks for a generic directional depth raster.
Same geometry, not surveyed accuracy or historical weather. Conservative
second gate is predeclared in CP052_RECOVERY_NOTE.md."""
import numpy as np,json,sys
from pathlib import Path
from PIL import Image
from scipy.spatial import cKDTree
root=Path(__file__).parent
conservative='--conservative' in sys.argv
D=json.loads((root/'data/cp052-depth-report.json').read_text())
R,U,S=map(np.array,(D['basis_R'],D['basis_U'],D['sun_direction']))
basis=np.stack([R,U,S],axis=1); N=D['map_size'][0];L=D['half_extent_sun_plane_m'];step=2*L/N
M=np.asarray(Image.open(root/'data/cp052-sun-depth.png').convert('RGB')).astype(np.uint32)
M=((M[:,:,0]<<16)|(M[:,:,1]<<8)|M[:,:,2]).astype(float)/16-350000
vb=np.memmap(root/'cp051-multisector-vb.bin',dtype='<f4',mode='r').reshape(-1,8)
tri=np.memmap(root/'cp051-multisector-idx.bin',dtype='<u4',mode='r').reshape(-1,3)
p=np.asarray(vb[:,:3],dtype=np.float64)@basis
cent=np.empty((len(tri),2),np.float32);rad=np.empty(len(tri),np.float32)
for i in range(0,len(tri),200000):
 t=p[tri[i:i+200000],:2];c=t.mean(1);cent[i:i+len(t)]=c;rad[i:i+len(t)]=np.sqrt(((t-c[:,None])**2).sum(2)).max(1)
groups=[]
for lo,hi in zip([-1,20,60,200,800],[20,60,200,800,np.inf]):
 ids=np.where((rad>lo)&(rad<=hi)&(np.abs(cent[:,0])<L+rad)&(np.abs(cent[:,1])<L+rad))[0]
 if len(ids):groups.append((ids,cKDTree(cent[ids]),float(rad[ids].max()+.1)))
def hit(q):
 ids=np.concatenate([i[t.query_ball_point(q,r)] for i,t,r in groups])
 T=p[tri[ids]];A=T[:,1]-T[:,0];B=T[:,2]-T[:,0];O=q-T[:,0,:2]
 det=A[:,0]*B[:,1]-A[:,1]*B[:,0];valid=np.abs(det)>1e-10;den=np.where(valid,det,1)
 a=(O[:,0]*B[:,1]-O[:,1]*B[:,0])/den;b=(A[:,0]*O[:,1]-A[:,1]*O[:,0])/den
 ok=valid&(a>=-1e-6)&(b>=-1e-6)&(a+b<=1.000001)
 depths=T[:,0,2]+a*A[:,2]+b*B[:,2]
 return depths[ok],ids[ok],a[ok],b[ok]
rng=np.random.default_rng(52891 if conservative else 52013);rows=[]
for view in [1,2,3]:
 def read(axis):
  a=np.asarray(Image.open(root/f'egl-cp051-candidate-world-{axis}-view-{view}.png').convert('RGB')).astype(np.uint32)
  return ((a[:,:,0]<<16)|(a[:,:,1]<<8)|a[:,:,2]).astype(float)/16-200000
 W=np.stack([read(a) for a in 'xyz'],axis=-1).reshape(-1,3);P=W@basis
 valid=np.flatnonzero((np.abs(P[:,:2])<L-2*step).all(1)&(W[:,1]>-1500))
 for i in rng.choice(valid,min(240,len(valid)),replace=False):
  x=P[i];depths,ids,a,b=hit(x[:2])
  if not len(ids):continue
  nearest=np.argmin(abs(depths-x[2]))
  if abs(depths[nearest]-x[2])>1.:continue
  t=tri[ids[nearest]];aa=a[nearest];bb=b[nearest]
  nr=(1-aa-bb)*vb[t[0],3:6]+aa*vb[t[1],3:6]+bb*vb[t[2],3:6];nr=nr/np.linalg.norm(nr);norm=nr@basis
  if norm[2]<.15:continue
  q=x.copy();q[2]=depths[nearest];exact=float(depths.max()-q[2]>1.)
  g=(q[:2]+L)/step-.5;k=np.floor(g).astype(int);f=g-k;pred=0.;errors=[];occlusions=[]
  for dx in [0,1]:
   for dy in [0,1]:
    ij=k+[dx,dy];u=(ij+.5)*step-L;h,*_=hit(u)
    if len(h):errors.append(float(abs(M[ij[1],ij[0]]-h.max())))
    expected=q[2]-np.clip(np.dot(norm[:2],u-q[:2])/norm[2],-3*step,3*step)
    delta=M[ij[1],ij[0]]-expected;t2=np.clip((delta-(1.+step*.5 if conservative else 1.))/2.,0,1);oc=t2*t2*(3-2*t2);occlusions.append(oc)
    pred+=oc*(f[0] if dx else 1-f[0])*(f[1] if dy else 1-f[1])
  old=float((1-aa-bb)*vb[t[0],6]+aa*vb[t[1],6]+bb*vb[t[2],6])
  if conservative:pred=max(1-old,min(occlusions))
  rows.append(dict(view=view,exact=exact,pred=pred,old=1-old,errors=errors,depth_delta=float(depths.max()-q[2])))
e=np.array([r['exact'] for r in rows]);a=np.array([r['pred'] for r in rows]);b=np.array([r['old'] for r in rows]);err=np.array([x for r in rows for x in r['errors']])
def metrics(x):return dict(mae=float(np.mean(abs(x-e))),balanced_accuracy=float(.5*((x[e==0]<.5).mean()+(x[e==1]>=.5).mean())) if (e==1).any() and (e==0).any() else None,lit_false_shadow=float((x[e==0]>=.5).mean()),shadow_recall=float((x[e==1]>=.5).mean()) if (e==1).any() else None)
result=dict(scope='Held actual visible projected points, exact independent triangle intersections, same rendered geometry not photographic accuracy',conservative=conservative,count=len(rows),exact_shadow=int(e.sum()),lit=int((e==0).sum()),map_center_depth_error_m_percentiles=np.percentile(err,[50,90,99,100]).tolist(),candidate=metrics(a),vertex_prior=metrics(b),rows=rows)
(root/('data/cp052-conservative-validation.json' if conservative else 'data/cp052-ray-validation.json')).write_text(json.dumps(result,indent=2))
print(json.dumps({k:v for k,v in result.items() if k!='rows'},indent=2))
