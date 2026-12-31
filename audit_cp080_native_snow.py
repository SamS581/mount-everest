#!/usr/bin/env python3
"""Light exact prior CP038 triangle vs dated native source snow-scope audit.
No geometry edit, native render, local snow/current condition or access claim.
2024 optical class is context only; terrain March2017 source is dated."""
from pathlib import Path
import json,hashlib,resource,time,numpy as np
from scipy.ndimage import map_coordinates,distance_transform_edt
from scipy.spatial import cKDTree
from pyproj import Transformer
p=Path('.');d=p/'data';start=time.monotonic()
# Predeclared gate: source visible qualified snow≥15% each fixed forward
# view; after a common relative height subtraction only, actual old
# triangle native pattern errors p95≥1m and ≥10% anchors >1m,
# source adjacent paired slope error RMS≥.25m/m. No correction if insufficient.
sp=(p/'prepare_cp078_stochastic_field.py').read_text();i=sp.index('s=(p/');j=sp.index('# Genuine CP019 portable')
exec(compile(sp[i:j],'<dated native source scope>', 'exec'),globals())
snow=np.logical_and.reduce([a==11 for a in classes]);assert snow.sum()==81
snow_margin=distance_transform_edt(np.pad(snow,1))[1:-1,1:-1]*20
def native(x,z):
 E,N=coords(x,z);u=(E+Xoff-gt[0])/4-.5;v=(N+Yoff-gt[3])/-4-.5
 h0=map_coordinates(h,[v,u],order=1,mode='constant',cval=np.nan)
 ok=(map_coordinates(valid.astype(np.float32),[v,u],order=1,mode='constant',cval=0)>.99999)&np.isfinite(h0)
 return E,N,h0,ok
def qualified(x,z):
 E,N,h0,q=native(x,z);u=(E+Xoff-gt[0])/4-.5;v=(N+Yoff-gt[3])/-4-.5
 q&=map_coordinates(dist,[v,u],order=1,mode='constant',cval=0)>=18
 cu=(E-cg[0])/20-.5;cv=(cg[3]-N)/20-.5
 q&=map_coordinates(snow_margin,[cv,cu],order=0,mode='constant',cval=0)>=20
 return q
# Source-only complete rays at frozen three virtual camera poses.
w,hp=80,45;yy,xx=np.indices((hp,w));q=(xx.ravel()+.5-w/2)/(hp/2);v=(hp/2-yy.ravel()-.5)/(hp/2);tan=np.tan(np.deg2rad(25))
rows=[];hits=[]
for i,view in enumerate(V[:3]):
 E0,N0,hh,ok=native(np.array([view['x']]),np.array([view['z']]));assert ok[0]
 F=np.array([np.sin(view['yaw'])*np.cos(view['pitch']),np.sin(view['pitch']),-np.cos(view['yaw'])*np.cos(view['pitch'])]);R=np.cross(F,[0,1,0]);R/=np.linalg.norm(R);U=np.cross(R,F)
 ray=F[None,:]+q[:,None]*tan*R+v[:,None]*tan*U;ray/=np.linalg.norm(ray,axis=1)[:,None]
 xyz=np.array([view['x'],float(hh[0])+1.65,view['z']]);alive=np.ones(len(ray),bool);last=1.65*np.ones(len(ray));pts=[]
 for t in np.arange(.5,160.51,1.):
  ids=np.flatnonzero(alive)
  if not len(ids):break
  P=xyz+ray[ids]*t;ee,nn,g,ok=native(P[:,0],P[:,2]);alive[ids[~ok]]=False
  gap=P[:,1]-g;f=(last[ids]>=0)&(gap<0)&ok;ff=ids[f]
  if len(ff):
   a=last[ff]/(last[ff]-gap[f]);Q=xyz+ray[ff]*(t-1+a[:,None]);good=qualified(Q[:,0],Q[:,2]);E,N=coords(Q[good,0],Q[good,2]);pts.extend(np.column_stack([E,N]).tolist());alive[ff]=False
  last[ids[ok]]=gap[ok]
 pts=np.array(pts);hits.append(pts);rows.append(dict(view=i+2,qualified_snow_first_hit_pixels=len(pts),fraction=len(pts)/(w*hp)))
allh=np.vstack(hits);assert len(allh)>0
# Native source centers ≤8m from a source-only visible confirmed snow ray.
G,N=np.meshgrid(gt[0]+(np.arange(h.shape[1])+.5)*4-Xoff,gt[3]-(np.arange(h.shape[0])+.5)*4-Yoff)
d2=cKDTree(allh);near=(G>=allh[:,0].min()-10)&(G<=allh[:,0].max()+10)&(N>=allh[:,1].min()-10)&(N<=allh[:,1].max()+10)&valid&(dist>=18)
rr,cc=np.where(near);Q=np.column_stack([G[rr,cc],N[rr,cc]]);ds,_=d2.query(Q);keep=ds<=8;rr=rr[keep];cc=cc[keep];Q=Q[keep]
tr=Transformer.from_crs(32645,3857,always_xy=True);xx,yy=tr.transform(Q[:,0],Q[:,1]);x=((xx-bounds[0])/merc-.5-o)*st;z=((bounds[3]-yy)/merc-.5-o)*st
ok=qualified(x,z);rr=rr[ok];cc=cc[ok];x=x[ok];z=z[ok];assert len(x)>100
# Exact old macro mesh is streamed in chunks, only local terrain triangles.
old=json.load(open(p/'expected-mesh/cp038-mixed-surface-report.json'))
for k in ('vb','idx','color'):assert hashlib.file_digest(open(p/f'cp038-mixed-{k}.bin','rb'),'sha256').hexdigest()==old['hashes'][k]
vb=np.memmap(p/'cp038-mixed-vb.bin','<f4','r').reshape(-1,8);idx=np.memmap(p/'cp038-mixed-idx.bin','<u4','r').reshape(-1,3)
loc=(vb[:,0]>=x.min()-10)&(vb[:,0]<=x.max()+10)&(vb[:,2]>=z.min()-10)&(vb[:,2]<=z.max()+10)&(vb[:,7]==0)
T=[]
for off in range(0,len(idx),100000):
 f=idx[off:off+100000];q=loc[f].all(1)
 if q.any():T.append(np.asarray(vb[f[q],:3],np.float64))
T=np.concatenate(T);assert len(T)>1000
A=T[:,0,[0,2]];AB=T[:,1,[0,2]]-A;AC=T[:,2,[0,2]]-A;den=AB[:,0]*AC[:,1]-AB[:,1]*AC[:,0]
assert (abs(den)>1e-10).all()
tree=cKDTree(T[:,:,[0,2]].mean(1));X=np.column_stack([x,z]);_,ids=tree.query(X,k=24);u=X[:,None,:]-A[ids]
aa=(u[:,:,0]*AC[ids,1]-u[:,:,1]*AC[ids,0])/den[ids];bb=(AB[ids,0]*u[:,:,1]-AB[ids,1]*u[:,:,0])/den[ids]
yes=(aa>=-1e-7)&(bb>=-1e-7)&(aa+bb<=1.0000001);y=T[ids,0,1]+aa*(T[ids,1,1]-T[ids,0,1])+bb*(T[ids,2,1]-T[ids,0,1])
lo=np.where(yes,y,np.inf).min(1);hi=np.where(yes,y,-np.inf).max(1);q=yes.any(1)&((hi-lo)<.02)
rr=rr[q];cc=cc[q];mY=(lo[q]+hi[q])*.5;src=h[rr,cc];diff=mY-src;common=float(np.median(diff));res=diff-common
# Native adjacent differential, independent of common offset and no fit.
resmap={(int(r),int(c)):float(a) for r,c,a in zip(rr,cc,res)};pairs=[]
for k,a in resmap.items():
 for dr,dc in ((0,1),(1,0)):
  v=resmap.get((k[0]+dr,k[1]+dc))
  if v is not None:pairs.append((a-v)/4)
rms=float(np.sqrt(np.mean(np.square(pairs))))
p95=float(np.percentile(abs(res),95));over=float(np.mean(abs(res)>1))
gate=bool(all(a['fraction']>=.15 for a in rows) and p95>=1 and over>=.10 and rms>=.25)
rep2=dict(scope='Light diagnostic on dated native sample morphology and actual CP038 prior interpolation. 2024 optical snow context only, no measured snow depth/current/access claim. Source-only first-ray support is not native RGB.',source_only_rows=rows,source_native_anchors_tested=len(res),adjacent_4m_pairs=len(pairs),common_offset_removed_for_relative_shape_only_m=common,relative_residual_MAE_m=float(np.mean(abs(res))),relative_residual_abs_p95_m=p95,relative_residual_fraction_gt_1m=over,adjacent_slope_error_RMS_m_per_m=rms,gate=gate,frozen_gates=dict(min_each_visible_snow_fraction=.15,abs_residual_p95_min_m=1,fraction_gt_1m_min=.10,adjacent_slope_rms_min=.25),elapsed_s=time.monotonic()-start,peak_rss_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
(d/'cp080-native-snow-audit.json').write_text(json.dumps(rep2,indent=2));print(json.dumps(rep2,indent=2))
