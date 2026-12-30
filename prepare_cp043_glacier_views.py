#!/usr/bin/env /usr/bin/python3
"""Predeclared fictional local eye scene selected from terrain-ray support.
No real glacier access or ascent claim; no rendered RGB used."""
from pathlib import Path
import numpy as np,json,hashlib
from osgeo import gdal
from pyproj import Transformer
from scipy.ndimage import map_coordinates
from scipy.spatial import cKDTree
p=Path(__file__).parent;d=p/'data'
q=json.load(open(d/'cp043-source-audit.json'));gt=q['crop_geotransform'];A=gdal.Open(str(d/'cp043-native-dem.tif')).ReadAsArray();B=gdal.Open(str(d/'cp043-native-aux.tif')).ReadAsArray();G=gdal.Open(str(d/'cp043-rgi1999-mask.tif')).ReadAsArray()
ok=(B[0]==1)&(B[1]>0)&(B[1]<=100)&np.isfinite(A)&(A>4000)&(A<9000)
bounds=json.load(open(d/'satellite-acquisition.json'))['grid']['bounds'];merc=(bounds[2]-bounds[0])/1024
lod=json.load(open(d/'lod-report.json'));s=lod['step_m'];o=lod['origin_px'];tf=Transformer.from_crs(3857,32645,always_xy=True);inv=Transformer.from_crs(32645,3857,always_xy=True)
def world(e,n):
 X,Y=inv.transform(e,n);return (X-bounds[0])/merc*s-(o+.5)*s,(bounds[3]-Y)/merc*s-(o+.5)*s
def source(x,z):
 X=bounds[0]+(x/s+o+.5)*merc;Y=bounds[3]-(z/s+o+.5)*merc;e,n=tf.transform(X,Y)
 return (n-gt[3])/-8-.5,(e-gt[0])/8-.5
def load(prefix):
 V=np.fromfile(p/f'{prefix}-vb.bin','<f4').reshape(-1,8);F=np.fromfile(p/f'{prefix}-idx.bin','<u4').reshape(-1,3);C=np.fromfile(p/f'{prefix}-color.bin',np.uint8).reshape(-1,4)
 mask=(V[:,7]==0)&(C[:,3]==0)&(V[:,0]>-11000)&(V[:,0]<-1800)&(V[:,2]>-3000)&(V[:,2]<7000)
 f=F[mask[F].all(axis=1)];T=V[f,:3].astype(float)
 C2=T[:,:,[0,2]];cent=C2.mean(1);tree=cKDTree(cent)
 def sample(x,z):
  x,z=np.broadcast_arrays(x,z);shape=x.shape;pts=np.stack([x,z],axis=-1).reshape(-1,2);out=np.zeros(len(pts));valid=np.zeros(len(pts),bool)
  # Nearby triangle centroid search, exact barycentric support for every
  # accepted sample. Any missed unusually elongated triangle is rejected.
  for j in range(0,len(pts),512):
   q=pts[j:j+512];_,ii=tree.query(q,k=32)
   tr=T[ii];A=tr[:,:,0,[0,2]];ab=tr[:,:,1,[0,2]]-A;ac=tr[:,:,2,[0,2]]-A;u=q[:,None,:]-A;det=ab[:,:,0]*ac[:,:,1]-ab[:,:,1]*ac[:,:,0];det=np.where(abs(det)<1e-9,1e-9,det)
   alpha=(u[:,:,0]*ac[:,:,1]-u[:,:,1]*ac[:,:,0])/det;beta=(ab[:,:,0]*u[:,:,1]-ab[:,:,1]*u[:,:,0])/det
   hit=(alpha>=-1e-7)&(beta>=-1e-7)&(alpha+beta<=1+1e-7);h=tr[:,:,0,1]+alpha*(tr[:,:,1,1]-tr[:,:,0,1])+beta*(tr[:,:,2,1]-tr[:,:,0,1]);v=hit.any(1)
   out[j:j+len(q)]=np.sum(np.where(hit,h,0),1)/np.maximum(hit.sum(1),1);valid[j:j+len(q)]=v
  return np.ma.array(out.reshape(shape),mask=~valid.reshape(shape))
 return sample
base=load('cp041-curved');new=load('cp043-glacier')
rr,cc=np.where(G.astype(bool)&ok);cx,cz=world(gt[0]+(np.mean(cc)+.5)*8,gt[3]-(np.mean(rr)+.5)*8)
# Candidate camera positions restricted to unchanged outside crop ring.
# Predetermined objective: broad exposed dated source region and changed
# relief along existing actual geometric ray sectors. Not real positions for access.
xs=np.arange(-7100,-4700,240);zs=np.arange(950,3350,240)
pts=[(x,z) for x in xs for z in [450.,3775.]]+[(x,z) for z in zs for x in [-7650.,-4340.]]
radius=np.arange(75.,3501,25);angles=np.linspace(-28,28,15)*np.pi/180
rank=[]
for i,(x,z) in enumerate(pts):
 h=base(x,z)
 if np.ma.is_masked(h):continue
 # camera faces centroid of independent historical outline support.
 yaw=float(np.arctan2(cx-x,-(cz-z)));a=yaw+angles
 X=x+np.sin(a)[:,None]*radius[None,:];Z=z-np.cos(a)[:,None]*radius[None,:]
 old=base(X,Z);cand=new(X,Z)
 if np.ma.getmaskarray(cand).any() or np.ma.getmaskarray(old).any():continue
 r,c=source(X,Z);inside=map_coordinates(ok.astype(float),[r,c],order=1,mode='constant',cval=0)>.999
 glac=map_coordinates(G.astype(float),[r,c],order=0,mode='constant',cval=0)>.5
 # apparent occlusion from sampled actual mesh at model eye height.
 elev=np.arctan2(cand-h-1.65,radius);visible=elev>=np.maximum.accumulate(elev,axis=1)-.003
 target=visible&inside&glac
 if target.sum()<30 or np.sum(target.any(1))<10:continue
 residual=np.abs(cand-old)
 if float(np.median(elev[target]))<-.35 or float(np.median(elev[target]))>.4:continue
 score=float(np.mean(target)*100+.02*np.mean(residual[target]))
 rank.append((score,i,yaw,float(np.median(elev[target])),int(target.sum()),float(np.mean(residual[target]))))
assert rank
score,i,yaw,elev,n,change=max(rank);x,z=pts[i]
pitch=float(np.clip(elev*.75,-.2,.16))
def pose(t,turn=0):
 xx=x+np.cos(yaw)*t;zz=z+np.sin(yaw)*t
 a=float(base(xx,zz));b=float(new(xx,zz));assert abs(a-b)<1e-5
 return dict(x=float(xx),z=float(zz),eye=a+1.65,yaw=yaw+turn,pitch=pitch,vfov=50,roll=0,translated_m=t)
samples=[pose(float(t)) for t in np.linspace(-4,4,81)]
r={'scope':'Fictional unchanged model eye-height scenic frames, source-based geometry criteria only. No real access/path/safety.','selection':'Fixed ring outside changed source crop; rays from each predeclared camera toward independent dated RGI polygon centroid, 15 rays 75–3500m; rank geometric foreground occlusion support and native-covered visible glacier region change; no RGB consulted.','tested_camera_count':len(pts),'eligible_count':len(rank),'score':score,'qualified_visible_historic_outline_ray_samples':n,'mean_absolute_old_new_ray_elevation_delta_m':change,'median_angular_target_elevation_rad':elev,'exact_same_eye_support_samples':len(samples),'eye_offset_m':1.65,'views':[pose(0),pose(-2),pose(2),pose(0,np.pi/4)],'samples':samples}
(d/'cp043-glacier-views.json').write_text(json.dumps(r,indent=2)+'\n'); print(json.dumps({k:v for k,v in r.items() if k!='samples'},indent=2))
