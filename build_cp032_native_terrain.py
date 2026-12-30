#!/usr/bin/env /usr/bin/python3
"""Optional dated stereo surface, shared source mesh refinement. No access claim."""
from pathlib import Path
import hashlib,json
import numpy as np
from osgeo import gdal
from pyproj import Transformer
from scipy.ndimage import map_coordinates,distance_transform_edt
p=Path(__file__).parent;d=p/'data';gdal.UseExceptions()
q=json.load(open(d/'cp032-source-audit.json'))
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
for name in ['dem','aux']:assert sha(d/f'cp032-nepaldtm-{name}.tif')==q['source_crop_checksums'][name]
ds=gdal.Open(str(d/'cp032-nepaldtm-dem.tif'));src=ds.ReadAsArray();gt=ds.GetGeoTransform()
aux=gdal.Open(str(d/'cp032-nepaldtm-aux.tif')).ReadAsArray()
valid=(aux[0]==1)&(aux[1]>0)&(aux[1]<=100)&np.isfinite(src)&(src>4000)&(src<9000)
height=np.where(valid,src,0.)
# Edge fade includes real invalid source and tile boundary; no use of
# Copernicus fill masquerading as 8m. Native source values remain exact.
dist=distance_transform_edt(np.pad(valid,1))[1:-1,1:-1]*8
bounds=json.load(open(d/'satellite-acquisition.json'))['grid']['bounds'];merc=(bounds[2]-bounds[0])/1024
lod=json.load(open(d/'lod-report.json'));s=lod['step_m'];o=lod['origin_px']
tf=Transformer.from_crs(3857,32645,always_xy=True)
cam=json.load(open(p/'egl-camera.json'));near=np.asarray(cam['points']+[[x['x'],x['z']] for x in cam['vista']+cam['moraine']],dtype=float)
offset=-q['stable_source_proxy_training']['median_m']
def smooth(a,b,x):
 t=np.clip((x-a)/(b-a),0,1);return t*t*(3-2*t)
def factors(x,z,old):
 r=z/s+o;c=x/s+o
 X=bounds[0]+(c+.5)*merc;Y=bounds[3]-(r+.5)*merc
 e,n=tf.transform(X,Y);u=(e-gt[0])/8-.5;v=(n-gt[3])/-8-.5
 support=map_coordinates(valid.astype(np.float32),[v,u],order=1,mode='constant',cval=0)
 h=map_coordinates(height,[v,u],order=1,mode='constant',cval=0)/np.maximum(support,.00001)
 fade=map_coordinates(dist,[v,u],order=1,mode='constant',cval=0)
 # Keep exactly original all scenery/eye supports and preserve the western
 # outer-coarse transition; use only bounded native-supported central faces.
 radius=np.full(len(x),np.inf)
 for px,pz in near:radius=np.minimum(radius,np.hypot(x-px,z-pz))
 # Source bounds and conservative protected scenery band, no real access.
 regional=np.minimum.reduce([(r-412)*s,(526-r)*s,(c-257)*s,(398-c)*s])
 w=smooth(8,100,fade)*smooth(0,160,regional)*smooth(100,180,radius)*(support>.99999)
 delta=h+offset-5000-old
 # Conservative outlier taper; not measured change classification.
 w*=1-smooth(100,145,np.abs(delta))
 return np.float32(w),np.float32(delta),np.float32(h+offset-5000)
oldv=np.fromfile(p/'mesh-vb.bin','<f4').reshape(-1,8)
oldf=np.fromfile(p/'mesh-idx.bin','<u4').reshape(-1,3)
oldc=np.fromfile(p/'scan-color.bin',np.uint8).reshape(-1,4)
assert len(oldv)==len(oldc);oldN=len(oldv)
v=oldv.copy();f=oldf.copy();baseY=oldv[:,1].copy();kind=(oldv[:,7]==0)&(oldc[:,3]==0)
xmin=(257-o)*s;xmax=(398-o)*s;zmin=(412-o)*s;zmax=(526-o)*s
inbox=(v[:,0]>xmin)&(v[:,0]<xmax)&(v[:,2]>zmin)&(v[:,2]<zmax)&kind
ix=np.flatnonzero(inbox);w,de,tar=factors(v[ix,0],v[ix,2],baseY[ix]);w0=np.zeros(len(v),np.float32);w0[ix]=w
v[ix,1]+=w*de;changed=np.flatnonzero(v[:,1]!=oldv[:,1]);print('changed original terrain vertices',len(changed),flush=True)
# Refinement rounds: common edge IDs exact and conforming partial split cases.
# Single split per long edge per round, 33.7m->16.9m->8.4m side;
# diagonal length may still exceed 8m. The source posting, not mesh, is 8m.
rounds=[]
for step in range(2):
 mask=(v[:,7]==0)
 inlocal=(v[:,0]>=xmin-55)&(v[:,0]<=xmax+55)&(v[:,2]>=zmin-55)&(v[:,2]<=zmax+55)
 face_local=np.flatnonzero(inlocal[f].any(axis=1)&mask[f].all(axis=1))
 lf=f[face_local].astype(np.int64)
 if not len(lf):break
 e=np.stack([lf[:,[0,1]],lf[:,[1,2]],lf[:,[2,0]]],1)
 e.sort(axis=-1);keys=e[:,:,0]*len(v)+e[:,:,1]
 uni,inv,cnt=np.unique(keys,return_inverse=True,return_counts=True)
 a=uni//len(v);c=uni%len(v);x=(v[a,0]+v[c,0])*.5;z=(v[a,2]+v[c,2])*.5
 by=(baseY[a]+baseY[c])*.5
 lens=np.hypot(v[c,0]-v[a,0],v[c,2]-v[a,2])
 W,D,T=factors(x,z,by)
 split=(cnt==2)&(lens>13.8)&(W>.20)
 ee=np.flatnonzero(split);assert len(ee)>0
 lookup=np.full(len(uni),-1,np.int64);lookup[ee]=np.arange(len(v),len(v)+len(ee))
 mid=lookup[inv].reshape(len(lf),3)
 # Interpolate original attributes, replace only source-supported height.
 nv=(v[a[ee]]+v[c[ee]])*.5;nv[:,1]=by[ee]+W[ee]*D[ee];nv[:,7]=0
 v=np.vstack([v,nv.astype('<f4')]);baseY=np.r_[baseY,by[ee]]
 w0=np.r_[w0,W[ee]]
 # Replace all impacted faces. Preserve orientation order; for two split
 # edges the shared corner is a single small triangle.
 nsplit=(mid>=0).sum(axis=1);take=nsplit>0;removed=lf[take];rr=mid[take];rep=[]
 for i,m in zip(removed,rr):
  a,b,c0=map(int,i);u,vv,w=map(int,m)
  count=(u>=0)+(vv>=0)+(w>=0)
  if count==3:rep.extend(((a,u,w),(u,b,vv),(w,vv,c0),(u,vv,w)))
  elif count==1:
   if u>=0:rep.extend(((a,u,c0),(u,b,c0)))
   elif vv>=0:rep.extend(((b,vv,a),(vv,c0,a)))
   else:rep.extend(((c0,w,b),(w,a,b)))
  else:
   if u>=0 and vv>=0:rep.extend(((u,b,vv),(a,u,vv),(a,vv,c0)))
   elif vv>=0 and w>=0:rep.extend(((vv,c0,w),(b,vv,w),(b,w,a)))
   else:rep.extend(((w,a,u),(c0,w,u),(c0,u,b)))
 nf=np.asarray(rep,dtype='<u4');keep=np.ones(len(f),bool);keep[face_local[take]]=False
 # Compare boundary edges exactly, no split at removed-patch perimeter.
 def boundary(A):
  ed=np.sort(np.vstack([A[:,[0,1]],A[:,[1,2]],A[:,[2,0]]]),axis=1);u,c=np.unique(ed,axis=0,return_counts=True);assert c.max()<=2;return u[c==1]
 oldb=boundary(removed);newb=boundary(nf);assert np.array_equal(oldb,newb)
 tri=v[nf,:3];cross=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]);assert np.min(cross[:,1])>0
 f=np.vstack([f[keep],nf]);rounds.append({'round':step+1,'split_shared_edges':len(ee),'removed_faces':len(removed),'replacement_faces':len(nf),'exact_local_boundary_edges':len(oldb),'positive_projected_min_double_area_m2':float(cross[:,1].min())});print(rounds[-1],flush=True)
# Geometry-derived affected normals only. Source material and old contact
# buffers unchanged (candidate native study); old shadow field not relit.
modified=w0>0
selected=np.flatnonzero(modified[f].any(axis=1)&(v[f,7]==0).all(axis=1))
tris=v[f[selected],:3];n=np.cross(tris[:,1]-tris[:,0],tris[:,2]-tris[:,0])
acc=np.zeros((len(v),3),np.float32)
for j in range(3):np.add.at(acc,f[selected,j],n)
use=modified & (np.linalg.norm(acc,axis=1)>1e-6)
v[use,3:6]=acc[use]/np.linalg.norm(acc[use],axis=1,keepdims=True)
vc=np.vstack([oldc,np.zeros((len(v)-oldN,4),np.uint8)])
# All original vertices outside supported/faded area are preserved exactly.
assert np.array_equal(v[:oldN][w0[:oldN]==0],oldv[w0[:oldN]==0])
assert np.array_equal(vc[:oldN],oldc)
# Source geometry camera protection: all vertices in 90m around existing
# fictional viewpoints exact, including rocks/near ground.
for x,z in near:
 m=np.hypot(oldv[:,0]-x,oldv[:,2]-z)<90
 assert np.array_equal(v[:oldN][m],oldv[m])
 assert not (np.hypot(v[oldN:,0]-x,v[oldN:,2]-z)<90).any()
assert f.max()<len(v) and np.isfinite(v).all()
v.astype('<f4').tofile(p/'cp032-nepal-vb.bin');f.astype('<u4').tofile(p/'cp032-nepal-idx.bin');vc.tofile(p/'cp032-nepal-color.bin')
use=np.flatnonzero(w0>.95);ww,dd,tt=factors(v[use,0],v[use,2],baseY[use])
rep={'selection':'candidate optional dated scene only','registered_vertical_offset_to_previous_scene_m':offset,'offset_scope':'scene consistency fitted frozen stable training blocks; not EGM2008 datum conversion or physical source alteration','mesh_original_vertices':oldN,'vertices':len(v),'triangles':len(f),'original_changed_vertices':len(changed),'unchanged_original_vertices':int((w0[:oldN]==0).sum()),'new_vertices':len(v)-oldN,'rounds':rounds,'source_near_full_weight_vertices':len(use),'source_near_full_weight_registered_surface_MAE_m':float(np.abs(v[use,1]-tt).mean()),'same_vertices_previous_interpolation_MAE_m':float(np.abs(baseY[use]-tt).mean()),'source_fit_only_not_independent_survey':True,'scenic_eye_and_90m_support_exact':True,'source_expected_error_max_m':10,'mesh_hashes':{x:sha(p/f'cp032-nepal-{x}.bin') for x in ['vb','idx','color']}}
(d/'cp032-mesh-report.json').write_text(json.dumps(rep,indent=2)+'\n');print(json.dumps(rep,indent=2))
