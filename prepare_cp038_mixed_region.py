#!/usr/bin/env /usr/bin/python3
"""Choose one 4m-source-supported mixed optical surface scene before images.
Independent source dates, 2024 autumn classifications distinct from dated geometry.
Not measured fine snow/rock, real access, logistics or route.
"""
from pathlib import Path
import numpy as np,json,hashlib,base64
from osgeo import gdal
from scipy.ndimage import map_coordinates,distance_transform_edt,uniform_filter,gaussian_filter
from pyproj import Transformer
p=Path(__file__).parent;d=p/'data';cam=json.load(open(p/'egl-camera.json'))
# Reproduce qualified 4m mask exactly, never use raw unsupported cells.
s=(p/'prepare_cp036_scenic_vista.py').read_text()
exec(compile(s[s.index('from pathlib import Path'):s.index('# deterministic grid')],'<verified CP034 source mask>','exec'))
meta=json.load(open(d/'cp017-native-acquisition.json'));N=meta['size']
dates=['2024-10-28','2024-11-07','2024-11-17'];D=[]
for date in dates:
 f=d/'satellite-cache'/f'cp017-native-{date}-scl.tif';assert hashlib.sha256(f.read_bytes()).hexdigest()==meta['dates'][date]['bands']['scl']['sha256']
 q=gdal.Open(str(f));D.append(q.ReadAsArray())
a,b,h=D;B=(a==5)&(b==5);S=(a==11)&(b==11)
# All source cells are 20m SCL resampled to ~10.12m model grid.
bounds=json.load(open(d/'satellite-acquisition.json'))['grid']['bounds'];merc=(bounds[2]-bounds[0])/1024
lod=json.load(open(d/'lod-report.json'));st=lod['step_m'];o=lod['origin_px'];tf=Transformer.from_crs(3857,32645,always_xy=True)
centerC,centerR=meta['dem_pixel_center'];win=meta['dem_window']
c,r=np.meshgrid(centerC-win+(np.arange(N)+.5)*win*2/N,centerR-win+(np.arange(N)+.5)*win*2/N)
X=bounds[0]+(c+.5)*merc;Y=bounds[3]-(r+.5)*merc;ee,nn=tf.transform(X,Y);u=(ee+Xoff-gt[0])/4-.5;v=(nn+Yoff-gt[3])/-4-.5
native=map_coordinates(valid.astype(np.float32),[v,u],order=1,mode='constant',cval=0)>.99999
x,z=(c-o)*st,(r-o)*st
near=np.full(x.shape,np.inf)
previous=cam['points']+[[i['x'],i['z']] for i in cam['vista']+cam['moraine']]
cp37=json.load(open(d/'cp036-scenic-vista.json'))['views'][0];previous+=[[cp37['x'],cp37['z']]]
for px,pz in previous:near=np.minimum(near,np.hypot(x-px,z-pz))
# Source-only training criterion: mixed local class with abundant native
# support and isolated from previously selected scenic camera geometry.
sourcef=uniform_filter(native.astype(float),size=19,mode='constant')
Bf=uniform_filter(B.astype(float),19,mode='constant')
Sf=uniform_filter(S.astype(float),19,mode='constant')
# choose a 2024 mixed-class transition at a reasonably flat digital triangle
# for finite camera interpolation only (not real access/safe terrain).
elev=map_coordinates(P8,[v,u],order=1,mode='constant',cval=0)
gy,gx=np.gradient(elev,st*2*win/N);slope=np.hypot(gx,gy)
region=(native&(sourcef>.96)&(Bf>.18)&(Sf>.18)&(near>220)&(slope<.38)&(r>420)&(r<518)&(c>265)&(c<390))
score=np.minimum(Bf,Sf)*sourcef+.12*(Bf+Sf)-.08*slope
assert region.any()
R,C=np.unravel_index(np.argmax(np.where(region,score,-1)),score.shape)
px,pz=float(x[R,C]),float(z[R,C]);print('eligible',int(region.sum()),'local source',sourcef[R,C],Bf[R,C],Sf[R,C],flush=True)
# Direction selected before render using the two-class boundary normal:
# favor viewing mixed snow and rock along border with uphill relief in
# the same source region (fixed eight-point geometry pose criterion).
radii=np.arange(25,151,10)/ (st*2*win/N)
metrics=[]
for k in range(8):
 yaw=k*np.pi/4;angle=yaw+np.linspace(-.7,.7,9);rr=R-np.cos(angle)[:,None]*radii;cc=C+np.sin(angle)[:,None]*radii
 bb=map_coordinates(B.astype(float),[rr,cc],order=1,mode='constant',cval=0).mean()
 ss=map_coordinates(S.astype(float),[rr,cc],order=1,mode='constant',cval=0).mean()
 nm=map_coordinates(native.astype(float),[rr,cc],order=1,mode='constant',cval=0).mean()
 eh=map_coordinates(elev,[rr,cc],order=1,mode='nearest')
 ang=np.arctan2(eh-elev[R,C]-1.65,radii[None,:]*st*2*win/N)
 horizon=float(np.median(np.max(ang,axis=1)))
 value=min(bb,ss)*nm+.06*(bb+ss)+.08*np.clip(horizon,0,.35)
 metrics.append((value,k,bb,ss,nm,horizon))
val,k,bb,ss,nm,horizon=max(metrics);yaw=k*np.pi/4;pitch=float(np.clip(horizon*.45,-.12,.12))
# Crop qualified class boundary local to proposed region, resampled SCL is
# deliberately not interpreted as finer pixels. Training only; held dates
# never choose position, fraction, appearance or shader parameters.
r0,r1=max(0,R-14),min(N,R+15);c0,c1=max(0,C-14),min(N,C+15)
Q=np.s_[r0:r1,c0:c1]
validclass=B|S
# Masked gaussian soft transition (roughly 20m bandwidth). Uncertain cells
# fade rather than invent classifications. Keep original independent optical
# data reported separately from derived material fraction.
K=gaussian_filter(validclass.astype(float),1.15,mode='nearest')
P=gaussian_filter(S.astype(float),1.15,mode='nearest')/np.maximum(K,.001)
# Use same mask for geometry and shader.
conf=K*native
# pack actual 29x29 world-fixed atlas. shader bilinear interpolation.
A=np.stack([P[Q],conf[Q],native[Q].astype(float)],axis=-1)
raw=np.round(np.clip(A,0,1)*255).astype(np.uint8).tobytes()
atlas={'width':A.shape[1],'height':A.shape[0],'bounds_world_m':[float(x[r0,c0]-st*win/N),float(z[r0,c0]-st*win/N),float(x[r1-1,c1-1]+st*win/N),float(z[r1-1,c1-1]+st*win/N)],'b64':base64.b64encode(raw).decode(),'sha256':hashlib.sha256(raw).hexdigest(),'source_class_posting_m':20,'scene_resampled_spacing_m':st*2*win/N}
(d/'cp038-transition-mask.json').write_text(json.dumps(atlas,separators=(',',':'))+'\n')
# Exact current CP037 mesh, not new selected geometry or photo projection.
V=np.fromfile(p/'cp037-snow-vb.bin','<f4').reshape(-1,8);F=np.fromfile(p/'cp037-snow-idx.bin','<u4').reshape(-1,3);col=np.fromfile(p/'cp037-snow-color.bin',np.uint8).reshape(-1,4)
box=(abs(V[:,0]-px)<40)&(abs(V[:,2]-pz)<40)&(V[:,7]==0)&(col[:,3]==0);T=V[F[box[F].all(axis=1)],:3].astype(float)
A=T[:,0,[0,2]];ab=T[:,1,[0,2]]-A;ac=T[:,2,[0,2]]-A;det=ab[:,0]*ac[:,1]-ab[:,1]*ac[:,0];assert abs(det).min()>0
def ground(x,z):
 u=np.array([x,z])-A;aa=(u[:,0]*ac[:,1]-u[:,1]*ac[:,0])/det;bb=(ab[:,0]*u[:,1]-ab[:,1]*u[:,0])/det
 ok=(aa>=-1e-7)&(bb>=-1e-7)&(aa+bb<=1+1e-7);assert ok.any()
 y=T[ok,0,1]+aa[ok]*(T[ok,1,1]-T[ok,0,1])+bb[ok]*(T[ok,2,1]-T[ok,0,1]);assert np.ptp(y)<.001
 return float(y.mean())
def pose(t,turn=0):
 x=px+np.cos(yaw)*t;z=pz+np.sin(yaw)*t
 return dict(x=float(x),z=float(z),eye=ground(x,z)+1.65,yaw=yaw+turn,pitch=pitch,vfov=50,roll=0,translated_m=t)
scope='Optional fictional scenic terrain based on 2017 DEM with separately interpreted 2024 autumn surface classes; not current, snow depth or actual access/real route.'
rep={'scope':scope,'training_dates':dates[:2],'held_date':dates[2],'selection':'19x19 local class density on frozen two-date source only; >96% native support, both bare/snow fractions >.18, old scenic centers >220m; eight headings scored by class representation and geometric relief. No rendered pixels or held source used to select.',
 'eligible_centres':int(region.sum()),'native_local_fraction':float(sourcef[R,C]),'bare_fraction':float(Bf[R,C]),'snow_fraction':float(Sf[R,C]),'direction_training_scores':metrics,
 'crop_training_bare':int(B[Q].sum()),'crop_training_snow':int(S[Q].sum()),'crop_held_bare':int((B&(h==5))[Q].sum()),'crop_held_snow':int((S&(h==11))[Q].sum()),'crop_total':int(B[Q].size),
 'global_native_both_bare':int((B&native).sum()),'global_native_both_snow':int((S&native).sum()),'global_native_held_bare':int((B&native&(h==5)).sum()),'global_native_held_snow':int((S&native&(h==11)).sum()),
 'views':[pose(0),pose(-2),pose(2),pose(0,np.pi/4)],'virtual_contact_samples':[pose(float(t)) for t in np.linspace(-4,4,81)]}
(d/'cp038-region-report.json').write_text(json.dumps(rep,indent=2)+'\n')
print(json.dumps({k:v for k,v in rep.items() if k!='virtual_contact_samples'},indent=2))
