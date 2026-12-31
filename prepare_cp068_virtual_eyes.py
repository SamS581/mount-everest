#!/usr/bin/env /usr/bin/python3
"""Exact fictional camera eye relative to two actual native heightfields.
No real physical access/route/safety information. Eye poses are renderer-only."""
from pathlib import Path
import json,hashlib,numpy as np
from scipy.ndimage import distance_transform_edt,label
from PIL import Image
from pyproj import Transformer
p=Path(__file__).parent;d=p/'data'
R=json.load(open(d/'cp068-virtual-ray-support.json'));assert R['candidate_gate_pass']
bare=np.array(Image.open(d/'cp068-persistent_bare-qualified-mask.png').convert('L'))>127
L,n=label(bare,np.ones((3,3),np.uint8));counts=np.bincount(L.ravel());counts[0]=0;k=int(np.argmax(counts));assert counts[k]==2902
inner=distance_transform_edt(np.pad(L==k,1))[1:-1,1:-1];rr,cc=np.unravel_index(int(np.argmax(inner)),inner.shape)
A=json.load(open(d/'cp054-pleiades-crop-acquisition.json'));gt=A['native_geotransform'];reg=json.load(open(d/'cp054-source-alignment-report.json'));Xoff,Yoff=reg['fitted_horizontal_source_sampling_shift_m']
lod=json.load(open(d/'lod-report.json'));o=lod['origin_px'];step=lod['step_m'];bounds=json.load(open(d/'satellite-acquisition.json'))['grid']['bounds'];merc=(bounds[2]-bounds[0])/1024
tf=Transformer.from_crs(32645,3857,always_xy=True)
e=gt[0]+(cc+.5)*4-Xoff;n=gt[3]-(rr+.5)*4-Yoff
def world(dx):
 a,b=tf.transform(e+dx,n);return np.array([(a-bounds[0])/merc*step-(o+.5)*step,(bounds[3]-b)/merc*step-(o+.5)*step])
coords=[world(x) for x in [0.,2.,-2.]];px,pz=coords[0]
def sha(f):return hashlib.file_digest(f.open('rb'),'sha256').hexdigest()
def grounds(prefix,report):
 m=json.load(open(report));assert all(sha(p/f'{prefix}-{k}.bin')==v for k,v in m['mesh_hashes'].items())
 V=np.memmap(p/f'{prefix}-vb.bin',dtype='<f4',mode='r').reshape(-1,8);F=np.memmap(p/f'{prefix}-idx.bin',dtype='<u4',mode='r').reshape(-1,3);C=np.memmap(p/f'{prefix}-color.bin',dtype='u1',mode='r').reshape(-1,4)
 box=(abs(V[:,0]-px)<65)&(abs(V[:,2]-pz)<65)&(V[:,7]==0)&(C[:,3]==0)
 parts=[]
 for i in range(0,len(F),200000):
  f=F[i:i+200000];parts.append(f[box[f].all(1)])
 tris=np.concatenate(parts);T=V[tris,:3].astype(float);A=T[:,0,[0,2]];ab=T[:,1,[0,2]]-A;ac=T[:,2,[0,2]]-A;det=ab[:,0]*ac[:,1]-ab[:,1]*ac[:,0];valid=abs(det)>1e-8
 A,ab,ac,det,T=[x[valid] for x in [A,ab,ac,det,T]]
 def ground(x):
  U=x-A;a=(U[:,0]*ac[:,1]-U[:,1]*ac[:,0])/det;b=(ab[:,0]*U[:,1]-ab[:,1]*U[:,0])/det;hit=(a>=-1e-7)&(b>=-1e-7)&(a+b<=1+1e-7);assert hit.any()
  h=T[hit,0,1]+a[hit]*(T[hit,1,1]-T[hit,0,1])+b[hit]*(T[hit,2,1]-T[hit,0,1]);assert np.ptp(h)<.001;return float(h.mean())
 return [ground(x) for x in coords]
old=grounds('cp051-multisector',d/'cp051-multisector-mesh-report.json');new=grounds('cp068-combined-native',d/'cp068-combined-mesh-report.json')
views=[]
for i,(xz,a,b,dx) in enumerate(zip(coords,old,new,[0.,2.,-2.])):
 pose=dict(x=float(xz[0]),z=float(xz[1]),eye=b+1.65,yaw=float(R['selected_heading_index']*np.pi/4),pitch=-.18,vfov=50,roll=0,translated_m=float(np.linalg.norm(xz-coords[0])*(1 if dx>=0 else -1)))
 views.append(dict(pose,prior_eye=a+1.65,old_absolute_valid_new_clearance_m=a+1.65-b,new_absolute_valid_old_clearance_m=b+1.65-a,vertical_eye_shift_m=b-a,source_grid_translation_m=dx))
res=dict(scope='Exact actual native mesh render-only fictional eye 1.65m above each model, source-derived virtual comparison positions, not usable real-world route or safe body access.',views=views,exact_old_eye_clearance_m=1.65,exact_new_eye_clearance_m=1.65,source_ray_gate=R['candidate_gate_pass'],camera_translation_scope='projected virtual source-grid ±2m, report actual model-space distance',same_absolute_eye_old_to_new_valid=all(v['old_absolute_valid_new_clearance_m']>.4 for v in views))
(d/'cp068-virtual-eye-report.json').write_text(json.dumps(res,indent=2));print(json.dumps(res,indent=2))
