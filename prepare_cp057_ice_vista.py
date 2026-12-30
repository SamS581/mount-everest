#!/usr/bin/env /usr/bin/python3
"""Deterministically frame largest corroborated dated source class on actual
model geometry. Fictional camera only, no real access/foothold/path or site safety."""
from pathlib import Path
import json,hashlib,math
import numpy as np
from PIL import Image
from scipy.ndimage import label,distance_transform_edt,map_coordinates
from osgeo import gdal
from pyproj import Transformer
gdal.UseExceptions();p=Path(__file__).parent;d=p/'data'
meta=json.load(open(d/'cp057-ice-class-audit.json'));mask=np.asarray(Image.open(d/'cp057-ice-class-audit-mask.png'))[:,:,2]>0
lab,n=label(mask);counts=np.bincount(lab.ravel());counts[0]=0;k=int(np.argmax(counts));Y,X=np.where(lab==k);gt=meta['grid_gt'];E=gt[0]+(X+.5)*2;N=gt[3]-(Y+.5)*2
lod=json.load(open(d/'lod-report.json'));B=json.load(open(d/'satellite-acquisition.json'))['grid']['bounds'];s=lod['step_m'];o=lod['origin_px'];merc=(B[2]-B[0])/1024;inv=Transformer.from_crs(32645,3857,always_xy=True);tf=Transformer.from_crs(3857,32645,always_xy=True);U,V=inv.transform(E,N);tx=(U-B[0])/merc*s-(o+.5)*s;tz=(B[3]-V)/merc*s-(o+.5)*s;cx,cz=float(np.mean(tx)),float(np.mean(tz))
# Exact triangulated virtual scene, not a route/terrain suitability assessment.
Vb=np.memmap(p/'cp054-pleiades-near-vb.bin',dtype='<f4',mode='r').reshape(-1,8);F=np.memmap(p/'cp054-pleiades-near-idx.bin',dtype='<u4',mode='r').reshape(-1,3);C=np.memmap(p/'cp054-pleiades-near-color.bin',dtype=np.uint8,mode='r').reshape(-1,4)
R=250.;vok=(abs(Vb[:,0]-cx)<R+15)&(abs(Vb[:,2]-cz)<R+15)&(Vb[:,7]==0)&(C[:,3]==0)
parts=[]
for a in range(0,len(F),200000):
 f=F[a:a+200000];parts.append(f[vok[f].all(1)])
faces=np.concatenate(parts);T=Vb[faces,:3].astype(float);A=T[:,0,[0,2]];ab=T[:,1,[0,2]]-A;ac=T[:,2,[0,2]]-A;det=ab[:,0]*ac[:,1]-ab[:,1]*ac[:,0];assert (abs(det)>1e-8).all()
norm=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]);norm/=np.linalg.norm(norm,axis=1,keepdims=True)
def exact(x,z):
 u=np.array([x,z])-A;alpha=(u[:,0]*ac[:,1]-u[:,1]*ac[:,0])/det;beta=(ab[:,0]*u[:,1]-ab[:,1]*u[:,0])/det;hit=(alpha>=-1e-7)&(beta>=-1e-7)&(alpha+beta<=1+1e-7)
 if not hit.any():return None,None
 y=T[hit,0,1]+alpha[hit]*(T[hit,1,1]-T[hit,0,1])+beta[hit]*(T[hit,2,1]-T[hit,0,1]);assert np.ptp(y)<.001
 return float(y.mean()),norm[hit].mean(0)
target=[];NN=[]
for x,z in zip(tx,tz):
 y,n=exact(x,z)
 if y is not None:target.append([x,y,z]);NN.append(n)
target=np.asarray(target);NN=np.asarray(NN);assert len(target)>.95*len(tx)
# 1m raster sampled from exact triangular surface, for conservative
# visibility-ranking proxy only. Actual renderer later verifies source visibility.
xbase=np.floor(cx-R);zbase=np.floor(cz-R);ng=int(2*R)+3;h=np.full((ng,ng),np.nan,np.float32)
for j,t in enumerate(T):
 xx=t[:,0];zz=t[:,2];xlo=max(0,int(np.ceil(xx.min()-xbase)));xhi=min(ng-1,int(np.floor(xx.max()-xbase)));zlo=max(0,int(np.ceil(zz.min()-zbase)));zhi=min(ng-1,int(np.floor(zz.max()-zbase)))
 if xlo>xhi or zlo>zhi:continue
 u,v=np.meshgrid(xbase+np.arange(xlo,xhi+1),zbase+np.arange(zlo,zhi+1));qx=u-A[j,0];qz=v-A[j,1];aa=(qx*ac[j,1]-qz*ac[j,0])/det[j];bb=(ab[j,0]*qz-ab[j,1]*qx)/det[j];ok=(aa>=-1e-7)&(bb>=-1e-7)&(aa+bb<=1+1e-7)
 yy=t[0,1]+aa*(t[1,1]-t[0,1])+bb*(t[2,1]-t[0,1]);q=h[zlo:zhi+1,xlo:xhi+1];q[ok]=yy[ok]
# Interpolated grid for ray clearance ranking; must remain within exact model
# raster support, and last 2m excluded to avoid evaluating target triangle.
valid=np.isfinite(h);sourceMask=np.asarray(Image.open(d/'cp054-qualified-native-mask.png'))>0
ds=gdal.Open(str(d/'cp054-pleiades-2017-control-crop.tif'));sg=ds.GetGeoTransform();registration=json.load(open(d/'cp054-source-alignment-report.json'));dx,dy=registration['fitted_horizontal_source_sampling_shift_m'];dist=distance_transform_edt(sourceMask)*4
def qualified_model(x,z):
 e,n=tf.transform(B[0]+(x/s+o+.5)*merc,B[3]-(z/s+o+.5)*merc)
 a=(e+dx-sg[0])/4-.5;b=(n+dy-sg[3])/-4-.5
 return bool(map_coordinates(dist,[[b],[a]],order=1,mode='constant',cval=0)[0]>20.)
Targ=target.mean(0);vf=50.;W=800;H=450;focal=H/(2*np.tan(np.radians(vf)/2));rank=[]
for r in [55.,75.,95.,120.,150.]:
 for theta in np.arange(24)*2*np.pi/24:
  x=cx+r*np.cos(theta);z=cz+r*np.sin(theta);y,_=exact(x,z)
  if y is None or not qualified_model(x,z):continue
  eye=np.array([x,y+1.65,z]);vec=Targ-eye;D=np.linalg.norm(vec);forward=vec/D;pitch=np.arcsin(forward[1])
  if abs(pitch)>.5:continue
  right=np.cross(forward,[0,1,0]);right/=np.linalg.norm(right);up=np.cross(right,forward);delta=target-eye;along=delta@forward;xp=delta@right;yp=delta@up;screen=(along>0)&(abs(xp/np.maximum(along,.01)*focal)<W*.48)&(abs(yp/np.maximum(along,.01)*focal)<H*.48)
  if screen.sum()<len(target)*.60:continue
  J=np.flatnonzero(screen);dest=target[J];D1=dest-eye;span=np.linalg.norm(D1[:,[0,2]],axis=1)
  # Fixed 64 interior fractional ray samples to target-minus-2m.
  frac=np.linspace(.02,1,64)[None,:]*(1-2/np.maximum(span,2.1))[:,None];Q=eye+frac[:,:,None]*D1[:,None,:]
  gy=(Q[:,:,2]-zbase);gx=(Q[:,:,0]-xbase)
  cover=map_coordinates(valid.astype(float),[gy,gx],order=1,mode='constant',cval=0)>.999
  hh=map_coordinates(np.where(valid,h,0),[gy,gx],order=1,mode='constant',cval=0)
  visible=np.all(cover&(hh<Q[:,:,1]-.12),axis=1)
  JJ=J[visible];rays=delta[JJ];d0=np.linalg.norm(rays,axis=1);area=4/np.maximum(.2,NN[JJ,1]);cos=np.maximum(0,np.sum(NN[JJ]*(-rays/d0[:,None]),axis=1));pa=(area*cos/np.maximum(1,d0*d0)*focal*focal).sum()
  if len(JJ)<30:continue
  # Score actual geometric projected source class coverage while preserving
  # broad contextual composition; no rendering or visual beauty selection.
  score=float(pa)
  yaw=float(np.arctan2(forward[0],-forward[2]));rank.append(dict(x=x,z=z,eye=y+1.65,yaw=yaw,pitch=float(pitch),vfov=vf,roll=0,translated_m=0,visible_source_cells=len(JJ),in_frame_source_cells=int(screen.sum()),projected_source_pixels_proxy=score,radial_model_m=r))
rank.sort(key=lambda r:-r['projected_source_pixels_proxy']);assert rank and rank[0]['projected_source_pixels_proxy']>5000,(len(rank),rank[:1])
best=rank[0];yaw=best['yaw'];rr=np.array([math.cos(yaw),math.sin(yaw)]);poses=[]
for t in [0,-2,2]:
 x,z=np.array([best['x'],best['z']])+rr*t;y,_=exact(x,z);assert y is not None and qualified_model(x,z);poses.append(dict(x=float(x),z=float(z),eye=float(y+1.65),yaw=yaw,pitch=best['pitch'],vfov=vf,roll=0,translated_m=t))
contacts=[]
for t in np.linspace(-2,2,81):
 x,z=np.array([best['x'],best['z']])+rr*t;y,_=exact(x,z);assert y is not None and qualified_model(x,z);contacts.append(float(y+1.65))
# Source mask only largest class; convert exact world-linear sampling to
# native renderer coordinates with 2m scene grid, no fabricated source detail.
xmin=np.floor(tx.min()-12);xmax=np.ceil(tx.max()+12);zmin=np.floor(tz.min()-12);zmax=np.ceil(tz.max()+12);nw=int(np.ceil((xmax-xmin)/2));nh=int(np.ceil((zmax-zmin)/2));xmax=xmin+2*nw;zmax=zmin+2*nh
gx,gz=np.meshgrid(xmin+(np.arange(nw)+.5)*2,zmin+(np.arange(nh)+.5)*2);e,n=tf.transform(B[0]+(gx/s+o+.5)*merc,B[3]-(gz/s+o+.5)*merc);v=(n-gt[3])/gt[5]-.5;u=(e-gt[0])/gt[1]-.5
Smap=map_coordinates((lab==k).astype(float),[v,u],order=1,mode='constant',cval=0)
atlas=np.rint(np.clip(Smap,0,1)*255).astype(np.uint8);f=d/'cp057-largest-ice-atlas.png';Image.fromarray(atlas).save(f)
report=dict(scope='Fictional scenic model camera selected by largest corroborated historical 2016 source-class cluster and preregistered geometry visibility; never actual access, safe terrain, route, current conditions or survey.',largest_component_cells=int(counts[k]),largest_component_area_m2=int(counts[k]*4),target_actual_model_cells=len(target),source_component_shape_2m_bounding_cells=[int(np.ptp(X)+1),int(np.ptp(Y)+1)],candidate_scored_count=len(rank),selected=best,alternate_scores=[r['projected_source_pixels_proxy'] for r in rank[1:6]],views=poses,actual_virtual_eye_clearance_m=1.65,contact_checks=len(contacts),max_adjacent_virtual_eye_delta_m=float(np.max(abs(np.diff(contacts)))),atlas_world_bounds_xz=[float(xmin),float(zmin),float(xmax),float(zmax)],atlas_size=[nw,nh],atlas_sha256=hashlib.sha256(f.read_bytes()).hexdigest(),visibility_scope='Proxy line clearance using exact model triangle raster at 1m and actual target triangle normals, actual native output not yet verified.')
(d/'cp057-ice-vista-report.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
