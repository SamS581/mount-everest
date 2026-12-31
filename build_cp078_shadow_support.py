#!/usr/bin/env python3
"""CP078 optional bounded real scan solar ray occlusion on exact CP038 receivers.
Generic source shapes and inferred sub-grid placement, not observed local conditions.
No real-world access or foothold claim. No invented radial shadow decals."""
from pathlib import Path
import json,hashlib,numpy as np,time,resource
from scipy.spatial import cKDTree
p=Path('.');d=p/'data';start=time.monotonic()
old=json.load(open(p/'expected-mesh/cp038-mixed-surface-report.json'))
r=json.load(open(d/'cp078-contact-field-report.json'));assert r['accepted']>=.70*r['planned']
sha=lambda f:hashlib.file_digest(f.open('rb'),'sha256').hexdigest()
for k in ('vb','idx','color'):assert sha(p/f'cp078-contact-{k}.bin')==r['exact_original_prefix'][k]['sha256']
base=np.memmap(p/'cp038-mixed-vb.bin','<f4','r').reshape(-1,8)
vb=np.memmap(p/'cp078-contact-vb.bin','<f4','r').reshape(-1,8)
idx=np.memmap(p/'cp078-contact-idx.bin','<u4','r').reshape(-1,3)
col=np.memmap(p/'cp038-mixed-color.bin',np.uint8,'r').reshape(-1,4)
n=len(base);assert n==r['previous_vertices']
views=old['views'];cx,cz=views[0]['x'],views[0]['z']
# Source eligibility is identical to frozen CP078 plan. Only recipients
# whose entire incident mesh triangles are verified source-bare are eligible.
sp=(p/'prepare_cp078_stochastic_field.py').read_text();i=sp.index('s=(p/');j=sp.index('# Genuine CP019 portable')
exec(compile(sp[i:j],'<CP078 frozen source>', 'exec'),globals())
# Source helper loads no mesh and may overwrite local aliases; fixed base above.
local=(abs(base[:,0]-cx)<90)&(abs(base[:,2]-cz)<90)&(base[:,7]==0.)&(col[:,3]==0)
orig_idx=idx[:r['previous_triangles']]
tri_id=np.flatnonzero(local[orig_idx].any(axis=1));f=np.asarray(orig_idx[tri_id]);u=np.unique(f)
elig=np.zeros(n,bool)
q,_=source(base[u,0].astype(float),base[u,2].astype(float))
elig[u]=q&local[u]
tri_ok=elig[f].all(axis=1)
# A receiver must have all incident triangles source-qualified; shadow
# interpolation therefore cannot spread outside independent source class.
unsupported=np.unique(f[~tri_ok]);elig[unsupported]=False
pos=np.asarray(base[u,:3],np.float64);del pos
max_edge=np.zeros(n,np.float32)
for a,b in ((0,1),(1,2),(2,0)):
 edge=np.linalg.norm(base[f[:,a],:3]-base[f[:,b],:3],axis=1)
 np.maximum.at(max_edge,f[:,a],edge);np.maximum.at(max_edge,f[:,b],edge)
# Max incident triangle edge, not only edges directly incident to receiver.
tri_extent=max_edge[f].max(1)
# conservative upper bound; neighboring triangle extents can only restrict.
for a in range(3):np.maximum.at(max_edge,f[:,a],tri_extent)
recv=np.flatnonzero(elig&(base[:,6]>0)&(max_edge>0));assert len(recv)>100
S=np.array(json.load(open(d/'lod-report.json'))['sun_east_up_south'],float);S/=np.linalg.norm(S);assert S[1]>.1
# Rays are exactly invariant under solar-direction projection onto y=0.
def proj(X):return X[:,[0,2]]-X[:,1,None]*(S[[0,2]]/S[1])
P0=np.asarray(base[recv,:3],np.float64);P0[:,1]+=.01
R=proj(P0);tree2=cKDTree(R);hit_all=np.zeros(len(recv),bool);occluded_qual=np.zeros(len(recv),bool);nrays=0;hits_per_scan=0;unbounded_hits=0
for scan in r['instances']:
 o=scan['vertex_start'];m=scan['vertex_count'];fstart=scan['triangle_start'];fend=fstart+scan['triangle_count']
 v=np.asarray(vb[o:o+m,:3],float);tri=np.asarray(idx[fstart:fend],int)-o
 assert tri.min()>=0 and tri.max()<m
 pp=proj(v);a=pp.min(0);b=pp.max(0);centre=(a+b)/2
 ids=np.array(tree2.query_ball_point(centre,float(np.linalg.norm(b-a)/2+.001)),int)
 if not len(ids):continue
 ids=ids[((R[ids]>=a-1e-8)&(R[ids]<=b+1e-8)).all(1)]
 if not len(ids):continue
 nrays+=len(ids)
 A=pp[tri[:,0]];B=pp[tri[:,1]]-A;C2=pp[tri[:,2]]-A;det=B[:,0]*C2[:,1]-B[:,1]*C2[:,0]
 keep=abs(det)>1e-10
 A=A[keep];B=B[keep];C2=C2[keep];det=det[keep];t=tri[keep]
 # Barycentric hit on actual scan surface; positive ray distance only.
 Y=v[t[:,0],1];dy1=v[t[:,1],1]-Y;dy2=v[t[:,2],1]-Y
 for j in range(0,len(ids),256):
  ii=ids[j:j+256];D=R[ii,None,:]-A
  u1=(D[:,:,0]*C2[:,1]-D[:,:,1]*C2[:,0])/det;u2=(B[:,0]*D[:,:,1]-B[:,1]*D[:,:,0])/det
  yy=Y+u1*dy1+u2*dy2
  h=((u1>=-1e-8)&(u2>=-1e-8)&(u1+u2<=1+1e-8)&(yy>P0[ii,1,None]+.001)).any(1)
  ids_hit=ii[h];hit_all[ids_hit]=True
  qualified=ids_hit[max_edge[recv[ids_hit]]<=2*scan['footprint_radius_m']]
  unbounded_hits+=int(len(ids_hit)-len(qualified));occluded_qual[qualified]=True
  hits_per_scan+=int(len(qualified)>0)
affected=recv[occluded_qual];gate=len(affected)>=100
# Unselected proof only if less than 100, geometry-only shade remains exact.
shadow_file=p/'cp078-shadow-vb.bin';mask_file=p/'cp078-mask-vb.bin'
assert np.min(base[:,7])>=0,'Negative existing kind prevents unambiguous marker'
# Make the exact same geometry, separate diagnostic only. Green carries
# interpolated support of modified shade; no texture or shape can turn green.
for fn,mode in ((shadow_file,'candidate'),(mask_file,'mask')):
 with fn.open('wb') as w:
  for lo in range(0,len(vb),100000):
   a=np.array(vb[lo:lo+100000]);k=affected[(affected>=lo)&(affected<lo+len(a))]-lo
   if gate:
    if mode=='candidate':a[k,6]=0.
    else:a[k,7]=-.125
   w.write(a.tobytes())
if not gate:assert sha(shadow_file)==r['exact_original_prefix']['vb']['sha256']==sha(mask_file)
else:
 sc=np.memmap(shadow_file,'<f4','r').reshape(-1,8);mc=np.memmap(mask_file,'<f4','r').reshape(-1,8)
 # Verify exact transformed scan vertices and original macro normals/positions.
 for lo in range(0,len(vb),100000):
  a=np.asarray(vb[lo:lo+100000]);b=np.asarray(sc[lo:lo+100000]);c=np.asarray(mc[lo:lo+100000])
  assert np.array_equal(a[:,:6],b[:,:6]) and np.array_equal(a[:,:6],c[:,:6])
  assert np.array_equal(a[:,7],b[:,7]) and np.array_equal(a[:,6],c[:,6])
  k=affected[(affected>=lo)&(affected<lo+len(a))]-lo;ok=np.ones(len(a),bool);ok[k]=False
  assert np.array_equal(a[ok],b[ok]) and np.array_equal(a[ok],c[ok])
  assert np.all(b[k,6]==0.) and np.all(c[k,7]==-.125)
rep=dict(scope='Exact source-bare bounded actual solar occlusion of illustrative scans under original generic sun; no measured local shade/current conditions/access.',candidate_shade_gate=bool(gate),minimum_actual_occluded_receivers=100,eligible_receivers=len(recv),tested_scan_receiver_rays=nrays,unique_actual_scan_occlusions=int(hit_all.sum()),qualified_vertex_occlusions=len(affected),coarse_hit_rejections=unbounded_hits,scan_hit_groups=hits_per_scan,source_entire_incident_triangle_support=True,positive_ray_bias_m=.01,max_incident_edge_relative_to_actual_footprint_radius=2,exact_macro_positions_normals=True,candidate_vb_sha256=sha(shadow_file),diagnostic_vb_sha256=sha(mask_file),unchanged_idx_sha256=r['exact_original_prefix']['idx']['sha256'],unchanged_color_sha256=r['exact_original_prefix']['color']['sha256'],elapsed_s=time.monotonic()-start,peak_rss_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
(d/'cp078-shadow-support-report.json').write_text(json.dumps(rep,indent=2))
np.save(p/'cp078-shadow-affected-vertices.npy',affected)
print(json.dumps(rep,indent=2))
