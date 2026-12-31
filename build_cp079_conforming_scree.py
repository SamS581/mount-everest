#!/usr/bin/env python3
"""CP079 one 90m generic CC0 analog residual; native four-metre controls
and exterior exact. Illustrative sub-grid shape only, not site survey,
current conditions, real route, access or safe footing.
Execute only after sole CPU grant."""
from pathlib import Path
import json,hashlib,numpy as np,time,resource
from PIL import Image
from scipy.ndimage import map_coordinates,distance_transform_edt
from scipy.interpolate import RegularGridInterpolator
from scipy.spatial import cKDTree
from scipy.sparse import csr_matrix
from scipy.sparse.linalg import lsmr
from pyproj import Transformer
import matplotlib.tri as mtri
p=Path('.');d=p/'data';start=time.monotonic()
sha=lambda f:hashlib.file_digest(f.open('rb'),'sha256').hexdigest()
pre=json.load(open(d/'cp079-slope-scope-private.json'));fit=json.load(open(d/'cp079-scan/gradient-scale-report.json'))
assert pre['gate'] and fit['gate'] and sha(d/'cp079-slope-scope-private.json')==json.load(open(d/'cp079-slope-scope-summary.json'))['private_plan_sha256']
X0,N0=pre['placement_utm_lower_corner'];amp=fit['positive_training_scale_m_per_unit']
source_file=d/'cp079-scan/rocky_terrain_03_disp_1k.png';acq79=json.load(open(d/'cp079-scan/acquisition.json'));assert sha(source_file)==acq79['files'][0]['sha256']
H79=np.asarray(Image.open(source_file),float)/65535
assert H79.shape==(1024,1024)
prior79=json.load(open(p/'expected-mesh/cp038-mixed-surface-report.json'))
for k in ('vb','idx','color'):assert sha(p/f'cp038-mixed-{k}.bin')==prior79['hashes'][k]
oldv=np.memmap(p/'cp038-mixed-vb.bin','<f4','r').reshape(-1,8);oldf=np.memmap(p/'cp038-mixed-idx.bin','<u4','r').reshape(-1,3);oldc=np.memmap(p/'cp038-mixed-color.bin',np.uint8,'r').reshape(-1,4);oldN=len(oldv)
# Exact source-only native and three-date persistent bare support.
sp=(p/'prepare_cp078_stochastic_field.py').read_text();i=sp.index('s=(p/');j=sp.index('# Genuine CP019 portable')
exec(compile(sp[i:j],'<frozen native eligibility>', 'exec'),globals())
# Gate entire source cells with conservative continuous clearance from
# unknown native samples and non-bare optical cells. Bounds are not routes.
dist_bare=distance_transform_edt(np.pad(source_bare,1))[1:-1,1:-1]*20
def support_clearance(x,z):
 E,N=coords(x,z);u=(E+Xoff-gt[0])/4-.5;v=(N+Yoff-gt[3])/-4-.5
 nd=map_coordinates(dist,[v,u],order=1,mode='constant',cval=0)-2.829
 cu=(E-cg[0])/20-.5;cv=(cg[3]-N)/20-.5
 bd=map_coordinates(dist_bare,[cv,cu],order=0,mode='constant',cval=0)-14.143
 q,_=source(x,z)
 return E,N,np.minimum(nd-18,bd),q
# Local bounded selection no mesh modification outside fully supported
# triangles. A triangle's diameter provides conservative clearance.
cx,cz=prior79['views'][0]['x'],prior79['views'][0]['z']
local=(abs(oldv[:,0]-cx)<240)&(abs(oldv[:,2]-cz)<240)&(oldv[:,7]==0)&(oldc[:,3]==0)
maybe=np.flatnonzero(local[oldf].all(axis=1));F0=np.asarray(oldf[maybe])
u0=np.unique(F0);e,n,clear,q=support_clearance(oldv[u0,0].astype(float),oldv[u0,2].astype(float))
inrect=(e>=X0)&(e<=X0+90)&(n>=N0)&(n<=N0+90)
margin=np.minimum.reduce([e-X0,X0+90-e,n-N0,N0+90-n,clear])
fi=np.searchsorted(u0,F0);p3=np.asarray(oldv[F0,:3],float)
diam=np.maximum.reduce([np.linalg.norm(p3[:,0,[0,2]]-p3[:,1,[0,2]],axis=1),np.linalg.norm(p3[:,1,[0,2]]-p3[:,2,[0,2]],axis=1),np.linalg.norm(p3[:,2,[0,2]]-p3[:,0,[0,2]],axis=1)])
good=(q[fi]&inrect[fi]).all(1)&(margin[fi].min(1)>diam*1.03)
selected=maybe[good];assert len(selected)>1000
lf=np.asarray(oldf[selected]).copy();ls=np.zeros(len(oldf),bool);ls[selected]=True;outside=np.asarray(oldf[~ls]).copy()
old_local=lf.copy()
def edge_boundary(A):
 ed=np.sort(np.vstack([A[:,[0,1]],A[:,[1,2]],A[:,[2,0]]]),axis=1);u,c=np.unique(ed,axis=0,return_counts=True);assert c.max()<=2
 return u[c==1]
outer=edge_boundary(lf);outer_ids=np.unique(outer)
# Protect all original vertices shared with other original faces; every
# interior movable vertex must be exclusively supported. Boundaries exact.
inside_ids=np.unique(lf);outside_ids=np.unique(outside);protected=np.union1d(outer_ids,np.intersect1d(inside_ids,outside_ids))
boundary_tree=cKDTree(oldv[protected][:,[0,2]])
def smooth(t):t=np.clip(t,0,1);return t*t*(3-2*t)
# Single 90m sample, no repetition. Same native sample anchor origin as
# placement exact source 4m grid. 90m end included separately.
px=90/1024
anchors=np.r_[0.,np.arange(4.,90.,4.),90.]
ry,rx=np.meshgrid(anchors,anchors,indexing='ij')
def scan(x,y):return map_coordinates(H79,[(90-y)/px-.5,x/px-.5],order=1,mode='nearest')
# y is north relative to frozen lower corner; source orientation not tuned.
coarse=scan(rx,ry);interp=RegularGridInterpolator((anchors,anchors),coarse,method='linear',bounds_error=False,fill_value=0)
def field(x,z):
 E,N=coords(x,z);u=E-X0;v=N-N0
 assert np.all((u>=-1e-4)&(u<=90.0001)&(v>=-1e-4)&(v<=90.0001))
 u=np.clip(u,0,90);v=np.clip(v,0,90)
 raw=amp*(scan(u,v)-interp((v,u)))
 bd,_=boundary_tree.query(np.column_stack([x,z]));w=smooth(bd/4.)*smooth(np.minimum.reduce([u,90-u,v,90-v])/4.)
 return raw*w
# Refine old exact mesh topology in local eligible region only, keeping
# all outer and protected vertex positions exact before displacement.
v=np.array(oldv);rounds=[]
for step in range(8):
 e=np.stack([lf[:,[0,1]],lf[:,[1,2]],lf[:,[2,0]]],1).astype(np.int64);e.sort(axis=-1);keys=e[:,:,0]*len(v)+e[:,:,1]
 uni,inv,cnt=np.unique(keys,return_inverse=True,return_counts=True);a=uni//len(v);b=uni%len(v)
 xy=(v[a,0]+v[b,0])*.5;zz=(v[a,2]+v[b,2])*.5
 length=np.hypot(v[b,0]-v[a,0],v[b,2]-v[a,2]);bd,_=boundary_tree.query(np.column_stack([xy,zz]));target=.45+.15*(1-smooth(bd/4.))
 ee=np.flatnonzero((cnt==2)&(length>target))
 if not len(ee):break
 lookup=np.full(len(uni),-1,np.int64);lookup[ee]=np.arange(len(v),len(v)+len(ee));mid=lookup[inv].reshape(len(lf),3)
 nv=(v[a[ee]]+v[b[ee]])*.5;nv[:,7]=0.;v=np.vstack([v,nv.astype('<f4')])
 take=(mid>=0).any(1);removed=lf[take];rr=mid[take];replacement=[]
 for f,m in zip(removed,rr):
  a,b,c=map(int,f);u,z,w=map(int,m);count=(u>=0)+(z>=0)+(w>=0)
  if count==3:replacement.extend(((a,u,w),(u,b,z),(w,z,c),(u,z,w)))
  elif count==1:
   if u>=0:replacement.extend(((a,u,c),(u,b,c)))
   elif z>=0:replacement.extend(((b,z,a),(z,c,a)))
   else:replacement.extend(((c,w,b),(w,a,b)))
  else:
   if u>=0 and z>=0:replacement.extend(((u,b,z),(a,u,z),(a,z,c)))
   elif z>=0 and w>=0:replacement.extend(((z,c,w),(b,z,w),(b,w,a)))
   else:replacement.extend(((w,a,u),(c,w,u),(c,u,b)))
 nf=np.asarray(replacement,'<u4');assert np.array_equal(edge_boundary(removed),edge_boundary(nf))
 mn=float(np.cross(v[nf[:,1],:3]-v[nf[:,0],:3],v[nf[:,2],:3]-v[nf[:,0],:3])[:,1].min());assert mn>0
 lf=np.vstack([lf[~take],nf]);rounds.append(dict(round=step+1,split_edges=len(ee),local_triangles=len(lf),minimum_projected_area_twice=mn));print(rounds[-1],flush=True)
assert np.array_equal(outer,edge_boundary(lf))
all_ids=np.unique(lf);mov=np.setdiff1d(all_ids,protected)
assert len(mov)>1000 and np.all(v[mov,7]==0)
# Native 4m control sample world points from official crop grid. Select
# any controls touching local mesh; no source heights invented and
# no changes to existing measured-macro interpolation at those points.
def tri_model(V,F):
 ids=np.unique(F);fi=np.searchsorted(ids,F);m=mtri.Triangulation(V[ids,0],V[ids,2],triangles=fi[:,[0,2,1]])
 return m,m.get_trifinder()
oldtri,oldfinder=tri_model(oldv,old_local);newtri,newfinder=tri_model(v,lf)
E,N=np.meshgrid(X0+np.arange(0,90.01,4),N0+np.arange(0,90.01,4));tr=Transformer.from_crs(32645,3857,always_xy=True)
XX,YY=tr.transform(E.ravel(),N.ravel());wx=(XX-bounds[0])/merc-.5-o;wz=(bounds[3]-YY)/merc-.5-o;wx*=st;wz*=st
oi=oldfinder(wx,wz);ni=newfinder(wx,wz);assert np.array_equal(oi>=0,ni>=0)
keep=oi>=0;wx=wx[keep];wz=wz[keep];oi=oi[keep];ni=ni[keep]
assert len(oi)>100
def bary(V,F,i,x,z):
 T=V[F[i],:3].astype(float);A=T[:,0,[0,2]];AB=T[:,1,[0,2]]-A;AC=T[:,2,[0,2]]-A;D=np.column_stack([x,z])-A;den=AB[:,0]*AC[:,1]-AB[:,1]*AC[:,0]
 a=(D[:,0]*AC[:,1]-D[:,1]*AC[:,0])/den;b=(AB[:,0]*D[:,1]-AB[:,1]*D[:,0])/den
 W=np.column_stack([1-a-b,a,b]);assert W.min()>-1e-4
 return W,(W*T[:,:,1]).sum(1)
WB,oldY=bary(oldv,old_local,oi,wx,wz);WN,baseY=bary(v,lf,ni,wx,wz)
assert np.max(abs(baseY-oldY))<=.001
# Desired coherent physical residual on exact support, no repeats. Sparse
# minimal-norm correction forces actual barycentric anchor equality,
# never modifies protected vertices or original outside geometry.
dh=field(v[mov,0].astype(float),v[mov,2].astype(float))
# All transformed positions checked again against frozen class/native.
_,_,_,actual_ok=support_clearance(v[mov,0].astype(float),v[mov,2].astype(float));assert actual_ok.all()
mapped=np.full(len(v),-1,int);mapped[mov]=np.arange(len(mov))
ix=mapped[lf[ni]];mask=ix>=0
rows=np.broadcast_to(np.arange(len(ni))[:,None],ix.shape)[mask];cols=ix[mask];weights=WN[mask]
A=csr_matrix((weights,(rows,cols)),shape=(len(ni),len(mov)))
rhs=oldY-baseY-A@dh
active=np.asarray(A.power(2).sum(1)).ravel()>1e-14
assert np.max(abs(rhs[~active]),initial=0)<=.001
sol=lsmr(A[active],rhs[active],atol=1e-12,btol=1e-12,maxiter=2000)[0]
nonzero=abs(sol)>1e-10;correction_rms=float(np.sqrt(np.mean(sol[nonzero]**2))) if nonzero.any() else 0.
assert correction_rms<=.10
delta=dh+sol;assert np.max(abs(delta))<=1.50
v[mov,1]+=delta.astype(np.float32)
_,newY=bary(v,lf,ni,wx,wz);anchor_max=float(np.max(abs(newY-oldY)));assert anchor_max<=.001
# Physically recompute normals from actual new triangles only. Original
# shade is preserved, appended shade interpolated by subdivision; no
# fabricated additional sun/occlusion or historical lighting claim.
T=v[lf,:3];n=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]);assert n[:,1].min()>0
acc=np.zeros((len(v),3),np.float32)
for j in range(3):np.add.at(acc,lf[:,j],n)
v[mov,3:6]=acc[mov]/np.linalg.norm(acc[mov],axis=1,keepdims=True)
assert np.array_equal(v[protected],oldv[protected])
nonmov=np.ones(oldN,bool);nonmov[mov[mov<oldN]]=False
assert np.array_equal(v[:oldN][nonmov],oldv[nonmov])
assert np.array_equal(v[:oldN][:,[0,2,6,7]],oldv[:,[0,2,6,7]]) and np.isfinite(v).all()
# Verify all previous camera supports exact without re-anchoring: no
# camera sample may enter the modified region.
cam=prior79['views']+prior79['contact_samples']
assert np.all(newfinder(np.array([a['x'] for a in cam]),np.array([a['z'] for a in cam]))<0)
f=np.vstack([outside,lf]);col=np.vstack([oldc,np.zeros((len(v)-oldN,4),np.uint8)])
for k,a in [('vb',v),('idx',f),('color',col)]:a.tofile(p/f'cp079-scree-{k}.bin')
# Preserve exact affected triangle IDs on both geometries for separate
# old/new depth-tested diagnostic masks, not material/physical RGB.
np.save(p/'cp079-old-affected-faces.npy',selected)
np.save(p/'cp079-new-affected-faces.npy',np.arange(len(outside),len(f),dtype=np.int64))
out=dict(scope='One source-calibrated generic 90m analog high-frequency terrain residual, 2017/2024 native support; not actual local survey/conditions/access. Existing measured macro geometry/anchors preserved.',old_local_faces=len(old_local),new_local_faces=len(lf),old_vertices=oldN,new_vertices=len(v),old_triangles=len(oldf),new_triangles=len(f),exterior_faces_exact=len(outside),protected_vertices_exact=len(protected),all_source_actual_vertices_qualified=True,native4m_actual_anchor_count=len(oi),native4m_actual_anchor_max_delta_m=anchor_max,correction_rms_nonzero_m=correction_rms,delta_abs_p95_m=float(np.percentile(abs(delta),95)),delta_abs_max_m=float(np.max(abs(delta))),prior_camera_and_motion_support_unchanged=len(cam),inherited_shade_unchanged=True,rounds=rounds,hashes={k:sha(p/f'cp079-scree-{k}.bin') for k in ('vb','idx','color')},elapsed_s=time.monotonic()-start,peak_rss_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
(d/'cp079-scree-report.json').write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2))
