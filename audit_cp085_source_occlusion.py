#!/usr/bin/env /usr/bin/python3
"""Bounded source-only positive occlusion audit on actual retained ancestor
vertices. Not final CP054 shading/geometry, local weather or access."""
import numpy as np,json,hashlib,time,resource
from pathlib import Path
from osgeo import gdal
from PIL import Image
from scipy.ndimage import map_coordinates,distance_transform_edt
from pyproj import Transformer
t=time.monotonic();D=gdal.Open('cp054-source.tif');H=D.ReadAsArray();g=D.GetGeoTransform();Q=np.asarray(Image.open('cp054-qualified-mask.png'))>0
assert H.shape==(701,751) and Q.shape==H.shape and Q.sum()==230392
Q&=np.isfinite(H)&(H>4000)&(H<9000);dist=distance_transform_edt(np.pad(Q,1))[1:-1,1:-1]*4
H0=np.where(Q,H,0.)
# Original inherited ancestor shade samples, not the CP054 final mesh.
V=np.memmap('../cp038-mixed-vb.bin',mode='r',dtype='<f4').reshape(-1,8);C=np.memmap('../cp038-mixed-color.bin',mode='r',dtype=np.uint8).reshape(-1,4);B=json.load(open('../data/satellite-acquisition.json'))['grid']['bounds'];L=json.load(open('../data/lod-report.json'));s=L['step_m'];o=L['origin_px'];m=(B[2]-B[0])/1024;tf=Transformer.from_crs(3857,32645,always_xy=True)
# Frozen original generic sun, source receiver and blocker full-confidence
# margin 65m, native modeled terrain solar problem, no observed weather.
S=np.array(L['sun_east_up_south'],float);S/=np.linalg.norm(S)
hz=np.hypot(S[0],S[2]);ux,uz=S[[0,2]]/hz;slope=S[1]/hz
def uv(x,z):
 E,N=tf.transform(B[0]+(x/s+o+.5)*m,B[3]-(z/s+o+.5)*m)
 return (N-4-g[3])/-4-.5,(E-4-g[0])/4-.5
def sample(A,v,u):return map_coordinates(A,[v,u],order=1,mode='constant',cval=0)
rec=[]
for start in range(0,len(V),100000):
 v=V[start:start+100000];E,N=tf.transform(B[0]+(v[:,0]/s+o+.5)*m,B[3]-(v[:,2]/s+o+.5)*m)
 M=(v[:,7]==0)&(C[start:start+len(v),3]==0)&(E>484400)&(E<486800)&(N>3094100)&(N<3095900)
 rec.append(v[M].copy())
v=np.concatenate(rec);z,x=v[:,2].astype(float),v[:,0].astype(float);r,c=uv(x,z)
known=(sample(Q.astype(float),r,c)>.99999)&(sample(dist,r,c)>65)
assert known.any();v=v[known];x=x[known];z=z[known];r=r[known];c=c[known]
y=sample(H0,r,c)
# Compute the same registered source surface slope at each retained vertex.
p0=sample(H0,*uv(x-4,z));p1=sample(H0,*uv(x+4,z));q0=sample(H0,*uv(x,z-4));q1=sample(H0,*uv(x,z+4))
normal=np.stack([-(p1-p0)/8,np.ones_like(y),-(q1-q0)/8],1);normal/=np.linalg.norm(normal,axis=1,keepdims=True)
cosine=normal@S
# Count only proven local blockers >5m above the generic direct ray
# across two consecutive 4m samples. Unknown or beyond-source never called lit.
blocked=np.zeros(len(v),bool);last=np.zeros(len(v),bool);first=np.zeros(len(v));maxex=np.full(len(v),-np.inf)
for d in np.arange(8.,2400.1,4.):
 rr,cc=uv(x+ux*d,z+uz*d);ok=(sample(Q.astype(float),rr,cc)>.99999)&(sample(dist,rr,cc)>65)
 excess=sample(H0,rr,cc)-y-slope*d
 this=ok&(excess>5.)
 hit=this&last&~blocked;first[hit]=d;blocked|=this&last;last=this
 maxex=np.maximum(maxex,np.where(ok,excess,-np.inf))
prior_bright=v[:,6]>.8;receivable=cosine>.1
mismatch=blocked&prior_bright&receivable
report={'scope':'Original CP038 retained source-qualified ancestor shade samples compared with positive native CP054 2017 source local blocker proxy. Not actual final CP054 visible shade; no known blocker not classified as lit; no reference weather/current conditions/access.','gate':'at least10% of original full-confidence source-supported receiver samples with positive source occlusion, inherited shade>.8 & direct geometric cosine>.1, then separate actual archived fixed+translated visibility; no shading or geometry candidate if fail','source_receiver_qualified':int(len(v)),'known_local_blockers':int(blocked.sum()),'original_shade_above_0_8':int(prior_bright.sum()),'positive_source_incidence':int(receivable.sum()),'proven_source_proxy_mismatch':int(mismatch.sum()),'mismatch_fraction':float(mismatch.mean()),'blocker_first_two_ray_samples_distance_quantiles_m':np.percentile(first[blocked],[0,50,95,100]).tolist() if blocked.any() else [],'mismatch_blocker_excess_quantiles_m':np.percentile(maxex[mismatch],[0,50,95,100]).tolist() if mismatch.any() else [],'pass_proxy_gate':bool(mismatch.mean()>=.10),'elapsed_s':time.monotonic()-t,'peak_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}
Path('cp085-source-occlusion-report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
