#!/usr/bin/env python3
"""Exact source-qualified inferred generic scan contact on immutable CP038.
Not actual rock survey, route, access/safe footing or present conditions."""
from pathlib import Path
import numpy as np,json,re,base64,hashlib,time,resource
from scipy.spatial import cKDTree
from scipy.ndimage import map_coordinates,distance_transform_edt
p=Path('.');d=p/'data';start=time.monotonic()
plan=json.load(open(d/'cp078-stochastic-rock-field-plan.json'));assert plan['gate'] and plan['strict_footprint_separation']
old=json.load(open(d/'expected-mesh/cp038-mixed-surface-report.json'));views=old['views'];C=np.array([views[0]['x'],views[0]['z']])
def sha(f):return hashlib.file_digest(f.open('rb'),'sha256').hexdigest()
for k in ('vb','idx','color'):assert sha(p/f'cp038-mixed-{k}.bin')==old['hashes'][k]
VV=np.memmap(p/'cp038-mixed-vb.bin','<f4','r').reshape(-1,8);FF=np.memmap(p/'cp038-mixed-idx.bin','<u4','r').reshape(-1,3);CC=np.memmap(p/'cp038-mixed-color.bin',np.uint8,'r').reshape(-1,4);nn=len(VV)
local=(abs(VV[:,0]-C[0])<92)&(abs(VV[:,2]-C[1])<92)&(VV[:,7]==0.)&(CC[:,3]==0)
ids=np.flatnonzero(local[FF].all(axis=1));T=np.asarray(VV[FF[ids],:3],np.float64);shade=np.asarray(VV[FF[ids],6],np.float64)
assert len(T)>1000
A=T[:,0,[0,2]];AB=T[:,1,[0,2]]-A;AC=T[:,2,[0,2]]-A;den=AB[:,0]*AC[:,1]-AB[:,1]*AC[:,0];assert np.all(abs(den)>1e-10)
tree=cKDTree(T[:,:,[0,2]].mean(axis=1))
def ground(X):
 Y=np.full(len(X),np.nan);S=np.full(len(X),np.nan);ambiguities=0
 for j in range(0,len(X),4096):
  P=X[j:j+4096];_,idx=tree.query(P,k=20);u=P[:,None,:]-A[idx]
  aa=(u[:,:,0]*AC[idx,1]-u[:,:,1]*AC[idx,0])/den[idx];bb=(AB[idx,0]*u[:,:,1]-AB[idx,1]*u[:,:,0])/den[idx]
  hit=(aa>=-1e-7)&(bb>=-1e-7)&(aa+bb<=1.0000001)
  y=T[idx,0,1]+aa*(T[idx,1,1]-T[idx,0,1])+bb*(T[idx,2,1]-T[idx,0,1])
  s=shade[idx,0]+aa*(shade[idx,1]-shade[idx,0])+bb*(shade[idx,2]-shade[idx,0])
  lo=np.where(hit,y,np.inf).min(1);hi=np.where(hit,y,-np.inf).max(1);good=hit.any(1)&((hi-lo)<.02)
  # Upper bound only within a verified single-valued sub-grid actual surface.
  q=np.argmax(np.where(hit,y,-np.inf),axis=1);r=np.arange(len(P));Y[j:j+len(P)][good]=y[r,q][good];S[j:j+len(P)][good]=s[r,q][good]
  ambiguities+=int((hit.any(1)&~good).sum())
 return Y,S,ambiguities
# Same exact dated source support arrays and class mask as frozen plan;
# independent every transformed scan vertex spot check after contact.
sp=(p/'prepare_cp078_stochastic_field.py').read_text();a=sp.index('s=(p/');b=sp.index('# Genuine CP019 portable')
exec(compile(sp[a:b],'<CP078 exact source eligibility>', 'exec'),globals())
# Restore actual CP038 center/ray ground index unaffected by source helper.
H=(p/'everest.html').read_bytes();assert hashlib.sha256(H).hexdigest()=='a48e13428cf55b46776655e452b90413c965c607e9a5acbdc3b708447f2012fb'
scan=json.loads(re.search(rb'<script id="terrain-data" type="application/json">([\s\S]*?)</script>',H)[1])['rockScans'];del H
assets={}
for name in ('rock_07','rock_09','stone_01'):
 for lod in ('fine','medium','coarse'):
  a=scan[name]['lods'][lod];raw={k:base64.b64decode(a[k]['b64']) for k in ('position','normal','color_ao','indices')}
  for k,v in raw.items():assert hashlib.sha256(v).hexdigest()==a[k]['sha256']
  v=np.frombuffer(raw['position'],'<f4').reshape(-1,3).astype(np.float64);n=np.frombuffer(raw['normal'],'<f4').reshape(-1,3).astype(np.float64);c=np.frombuffer(raw['color_ao'],np.uint8).reshape(-1,4);f=np.frombuffer(raw['indices'],'<u2').reshape(-1,3).astype(np.uint32);assert f.max()<len(v)
  assets[name,lod]=(v,n,c,f)
del scan
P=np.array([[v['x'],v['z']] for v in plan['positions']]);Dia=np.array([v['max_plan_extent_m'] for v in plan['positions']])
# Exact terrain center plus four independent local orientation contacts.
offs=np.stack([np.zeros_like(P),np.column_stack([Dia*.25,np.zeros(len(P))]),np.column_stack([-Dia*.25,np.zeros(len(P))]),np.column_stack([np.zeros(len(P)),Dia*.25]),np.column_stack([np.zeros(len(P)),-Dia*.25])],axis=1)
yy,_,amb=ground((P[:,None,:]+offs).reshape(-1,2));yy=yy.reshape(-1,5);good=np.isfinite(yy).all(1)
slope=np.stack([(yy[:,1]-yy[:,2])/(Dia*.5), (yy[:,3]-yy[:,4])/(Dia*.5)],axis=1)
norm=lambda q:q/np.maximum(np.linalg.norm(q,axis=-1,keepdims=True),1e-9)
N=norm(np.stack([-slope[:,0],np.ones(len(P)),-slope[:,1]],axis=1))
vv=[];ff=[];cc=[];records=[];rejected={};offset=nn
def rej(k):rejected[k]=rejected.get(k,0)+1
# Use original fixed-world LOD thresholds, not camera-driven popping.
for i,v in enumerate(plan['positions']):
 if not good[i]:rej('terrain-center-ring-missing');continue
 if np.linalg.norm(slope[i])>.85:rej('too-steep-visual-contact');continue
 r=float(np.linalg.norm(P[i]-C));lod='fine' if r<=18 else 'medium' if r<=45 else 'coarse'
 X,n,c,f=assets[v['prototype'],lod];diam=Dia[i]/max(np.ptp(X[:,0]),np.ptp(X[:,2]))
 ang=v['world_yaw'];tx=np.array([np.cos(ang),0.,np.sin(ang)]);tx=norm(tx-N[i]*(tx@N[i]));tz=np.cross(tx,N[i]);M=np.stack([tx,N[i],tz],axis=1)
 W=(X*diam)@M.T;rockh=float(np.ptp(X[:,1])*diam);W+=np.array([P[i,0],yy[i,0]-v['embedding_fraction']*rockh,P[i,1]])
 # Every transformed vertex must remain within frozen physical projected
 # nonoverlap footprint and source-supported class. No rescale to pass.
 if np.max(np.linalg.norm(W[:,[0,2]]-P[i],axis=1))>.58*Dia[i]:rej('tilted-footprint-exceeds-frozen');continue
 q,_=source(W[:,0],W[:,2])
 if not q.all():rej('source-footprint-failed');continue
 yyv,ssv,ambiguity=ground(W[:,[0,2]])
 if not np.isfinite(yyv).all() or not np.isfinite(ssv).all():rej('triangle-contact-unknown');continue
 gap=W[:,1]-yyv;lower=X[:,1]<=X[:,1].min()+.20*np.ptp(X[:,1])
 if lower.sum()==0 or np.mean(gap[lower]<-.002)<.25 or gap.min()>-.01 or gap.max()<.05 or np.mean(gap>.01)<.30:
  rej('insufficient-burial-or-exposure');continue
 nv=norm(n@M.T);B=np.empty((len(W),8),np.float32);B[:,:3]=W;B[:,3:6]=nv;B[:,6]=ssv;B[:,7]=1.079
 vv.append(B);ff.append(f+offset);cc.append(c)
 records.append(dict(plan_index=i,prototype=v['prototype'],lod=lod,vertex_start=offset,vertex_count=len(B),triangle_start=sum(len(x) for x in ff)-len(f)+len(FF),triangle_count=len(f),footprint_radius_m=float(np.max(np.linalg.norm(W[:,[0,2]]-P[i],axis=1))),burial_min_m=float(gap.min()),exposed_max_m=float(gap.max()),lower_burial_fraction=float(np.mean(gap[lower]<-.002)),exposed_vertex_fraction=float(np.mean(gap>.01))))
 offset+=len(B)
# All original terrain and old scan bytes are exact, only append new.
assert vv and len(records)>=.70*len(plan['positions'])
B=np.concatenate(vv);I=np.concatenate(ff);Co=np.concatenate(cc);assert I.min()>=nn and I.max()<nn+len(B)
out={}
for k,a,b in [('vb',VV,B),('idx',FF,I),('color',CC,Co)]:
 f=p/f'cp078-contact-{k}.bin'
 with f.open('wb') as w:
  # original prefix streamed exact, no original pose changes or shading yet
  for j in range(0,len(a),100000):w.write(np.ascontiguousarray(a[j:j+100000]).tobytes())
  w.write(np.ascontiguousarray(b).tobytes())
 with f.open('rb') as q:
  h=hashlib.sha256();remain=a.nbytes
  while remain:
   block=q.read(min(remain,1024*1024));assert block;h.update(block);remain-=len(block)
  assert h.hexdigest()==old['hashes'][k]
 out[k]=dict(bytes=f.stat().st_size,sha256=sha(f),exact_original_prefix=True)
rep=dict(scope='Exact original CP038 macro geometry/old assets preserved; generic CC0 scans inferred physically grounded sub-grid placements only, not measured actual terrain rocks/access/current. No shadow change or native rendering yet.',planned=len(plan['positions']),accepted=len(records),rejected=rejected,new_vertices=len(B),new_triangles=len(I),previous_vertices=nn,previous_triangles=len(FF),all_source_actual_vertices_qualified=True,all_actual_contact_checks=True,exact_original_prefix=out,elapsed_s=time.monotonic()-start,peak_rss_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,instances=records)
(d/'cp078-contact-field-report.json').write_text(json.dumps(rep,indent=2));print(json.dumps({k:v for k,v in rep.items() if k!='instances'},indent=2))
