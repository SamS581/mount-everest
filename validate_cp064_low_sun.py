#!/usr/bin/env /usr/bin/python3
"""Actual prior camera sample rays on exact prior CP051 geometry.
Frozen CP064-DIRECTIONAL-VISIBILITY-DESIGN gates, no survey/conditions claim."""
from pathlib import Path
import numpy as np,json,hashlib,resource,time
from PIL import Image
from scipy.spatial import cKDTree
p=Path(__file__).parent; t=time.monotonic()
def sha(f):return hashlib.file_digest(f.open('rb'),'sha256').hexdigest()
expected=json.load(open(p/'expected-mesh/cp051-multisector-mesh-report.json'))['mesh_hashes']
for k,v in expected.items():assert sha(p/f'cp051-multisector-{k}.bin')==v
maps=[]
for name in ['near','far']:
 D=json.load(open(p/f'data/cp064-{name}-depth-report.json'));P=p/f'data/cp064-{name}-sun-depth.png';assert sha(P)==D['png_sha256']
 a=np.asarray(Image.open(P).convert('RGB')).astype(np.uint32);a=(a[:,:,0]<<16)|(a[:,:,1]<<8)|a[:,:,2]
 maps.append((name,D,a))
D=maps[0][1];R,U,S=map(np.array,(D['basis_R'],D['basis_U'],D['sun_direction']));BAS=np.stack([R,U,S],axis=1)
assert np.array_equal(maps[1][1]['sun_direction'],D['sun_direction'])
vb=np.memmap(p/'cp051-multisector-vb.bin',dtype='<f4',mode='r').reshape(-1,8);tri=np.memmap(p/'cp051-multisector-idx.bin',dtype='<u4',mode='r').reshape(-1,3)
xyz=np.asarray(vb[:,:3],dtype=np.float64)@BAS
cent=np.empty((len(tri),2),np.float32);rad=np.empty(len(tri),np.float32)
for i in range(0,len(tri),200000):
 T=xyz[tri[i:i+200000],:2];C=T.mean(1);cent[i:i+len(T)]=C;rad[i:i+len(T)]=np.sqrt(((T-C[:,None])**2).sum(2)).max(1)
groups=[]
for lo,hi in zip([-1,20,60,200,800],[20,60,200,800,np.inf]):
 ids=np.flatnonzero((rad>lo)&(rad<=hi))
 if len(ids):groups.append((ids,cKDTree(cent[ids]),float(rad[ids].max()+.1)))
def hit(q):
 ids=np.concatenate([i[T.query_ball_point(q,r)] for i,T,r in groups]);A=xyz[tri[ids]]
 v=A[:,1]-A[:,0];w=A[:,2]-A[:,0];o=q-A[:,0,:2];det=v[:,0]*w[:,1]-v[:,1]*w[:,0];ok=np.abs(det)>1e-10;den=np.where(ok,det,1)
 a=(o[:,0]*w[:,1]-o[:,1]*w[:,0])/den;b=(v[:,0]*o[:,1]-v[:,1]*o[:,0])/den
 ok&=(a>=-1e-6)&(b>=-1e-6)&(a+b<=1.000001)
 return (A[:,0,2]+a*v[:,2]+b*w[:,2])[ok],ids[ok],a[ok],b[ok]
rng=np.random.default_rng(641093);rows=[];views=[]
for view in range(1,7):
 def read(axis):
  raw=np.asarray(Image.open(p/f'egl-cp051-peak-world-{axis}-view-{view}.png').convert('RGB')).astype(np.uint32)
  return ((raw[:,:,0]<<16)|(raw[:,:,1]<<8)|raw[:,:,2]).astype(float)/16-200000
 W=np.stack([read(a) for a in 'xyz'],axis=-1).reshape(-1,3);P=W@BAS
 valid=np.flatnonzero((W[:,1]>-1500)&(np.abs(W[:,0])<165000)&(np.abs(W[:,2])<165000))
 chosen=rng.choice(valid,min(400,len(valid)),replace=False);matches=0;faces=0
 for i in chosen:
  q=P[i];depths,ids,a,b=hit(q[:2])
  if not len(ids):continue
  k=np.argmin(abs(depths-q[2]))
  if abs(depths[k]-q[2])>1:continue
  matches+=1;f=tri[ids[k]];aa=a[k];bb=b[k];n=(1-aa-bb)*vb[f[0],3:6]+aa*vb[f[1],3:6]+bb*vb[f[2],3:6];n/=np.linalg.norm(n);norm=n@BAS
  if norm[2]<=.08:continue
  faces+=1;q=q.copy();q[2]=depths[k];exact=bool(depths.max()-q[2]>1.)
  row=dict(view=view,pixel=int(i),exact=exact,map=None,pred=None,delta=float(depths.max()-q[2]))
  for name,D,M in maps:
   L=D['half_extent_sun_plane_m'];N=M.shape[0];step=2*L/N
   uv=(q[:2]+L)/step-.5;ij=np.floor(uv).astype(int);u=uv-ij
   if (ij<0).any() or (ij>=N-1).any():continue
   pred=0.;known=True
   for dx in [0,1]:
    for dy in [0,1]:
     j=ij+[dx,dy];depth=M[j[1],j[0]]
     if depth==0:known=False;break
     delta=(j-uv)*step
     receiver=q[2]-np.clip(norm[:2]@delta/norm[2],-3*step,3*step)
     error=depth/16.-350000.-receiver
     a2=np.clip((error-1.-.5*step)/2.,0,1);occ=a2*a2*(3-2*a2)
     pred+=occ*(u[0] if dx else 1-u[0])*(u[1] if dy else 1-u[1])
    if not known:break
   if known:row.update(map=name,pred=float(pred));break
  rows.append(row)
 views.append(dict(view=view,sampled=len(chosen),matched=matches,direct_facing=faces))
def metrics(rr):
 ee=np.array([r['exact'] for r in rr],bool);a=np.array([r['pred']>=.5 for r in rr],bool);lit=int((~ee).sum());sh=int(ee.sum())
 fs=float(a[~ee].mean()) if lit else None;rec=float(a[ee].mean()) if sh else None
 return dict(count=len(rr),lit=lit,shadow=sh,false_shadow=fs,shadow_recall=rec,balanced_accuracy=.5*(1-fs+rec) if fs is not None and rec is not None else None)
known=[r for r in rows if r['map'] is not None];m=metrics(known);cov=len(known)/max(len(rows),1)
passed=(m['count']>=100 and m['lit']>=20 and m['shadow']>=20 and cov>=.8 and m['balanced_accuracy']>=.8 and m['false_shadow']<=.15 and m['shadow_recall']>=.7)
result=dict(scope='Actual prior camera coordinate rays against exact prior mesh, generic sun and finite geometry only; no survey/weather/conditions accuracy claim.',passed=bool(passed),seed=641093,source_views=views,known_map_coverage=cov,combined=m,near=metrics([r for r in known if r['map']=='near']),far=metrics([r for r in known if r['map']=='far']),unknown=len(rows)-len(known),rows=rows,elapsed_s=time.monotonic()-t,peak_rss_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
(p/'data/cp064-held-low-sun-validation.json').write_text(json.dumps(result,indent=2));print(json.dumps({k:v for k,v in result.items() if k!='rows'},indent=2))
