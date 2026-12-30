#!/usr/bin/env /usr/bin/python3
"""Pre-render deterministic geometric selection of fictional scenic camera.
No actual access, route, terrain safety or contemporary glacier claims.
The bounded virtual camera segment is a render-space movement test only.
"""
from pathlib import Path
import numpy as np,json,hashlib
from osgeo import gdal
from pyproj import Transformer
from scipy.ndimage import map_coordinates,distance_transform_edt,gaussian_filter
p=Path(__file__).parent;d=p/'data';cam=json.load(open(p/'egl-camera.json'))
source=gdal.Open(str(d/'cp034-pleiades-2017-crop.tif'));h=source.ReadAsArray();gt=source.GetGeoTransform()
h8=gdal.Open(str(d/'cp032-nepaldtm-dem.tif'));H8=h8.ReadAsArray();hg=h8.GetGeoTransform()
aux=gdal.Open(str(d/'cp032-nepaldtm-aux.tif')).ReadAsArray();q=json.load(open(d/'cp034-source-alignment-report.json'))
Xoff,Yoff=q['fitted_horizontal_source_sampling_shift_m'];hv=(aux[0]==1)&(aux[1]>0)&(aux[1]<=100)&np.isfinite(H8)&(H8>4000)&(H8<9000)
E,N=np.meshgrid(gt[0]+(np.arange(h.shape[1])+.5)*4,gt[3]-(np.arange(h.shape[0])+.5)*4)
U=(E-Xoff-hg[0])/hg[1]-.5;V=(N-Yoff-hg[3])/hg[5]-.5
hmask=map_coordinates(hv.astype(np.float32),[V,U],order=1,mode='constant',cval=0)
prior=map_coordinates(np.where(hv,H8,0.),[V,U],order=1,mode='constant',cval=0)/np.maximum(hmask,.00001)
valid0=np.isfinite(h)&(h>4000)&(h<9000)
P8=gaussian_filter(np.where(valid0,h,0.),.8)/np.maximum(.001,gaussian_filter(valid0.astype(np.float32),.8))
valid=valid0&(hmask>.99999)&(np.abs(P8-prior-q['fitted_vertical_P_minus_NepalDTM_m'])<18.)
dist=distance_transform_edt(np.pad(valid,1))[1:-1,1:-1]*4
# deterministic grid, pose selection independent of all RGB renders.
bounds=json.load(open(d/'satellite-acquisition.json'))['grid']['bounds'];merc=(bounds[2]-bounds[0])/1024
lod=json.load(open(d/'lod-report.json'));s=lod['step_m'];o=lod['origin_px']
tf=Transformer.from_crs(32645,3857,always_xy=True)
def world(E,N):
 X,Y=tf.transform(E-Xoff,N-Yoff);return ((X-bounds[0])/merc-.5-o)*s,((bounds[3]-Y)/merc-.5-o)*s
rr,cc=np.meshgrid(np.arange(24,h.shape[0]-24,20),np.arange(24,h.shape[1]-24,20),indexing='ij');rr=rr.ravel();cc=cc.ravel()
x,z=world(E[rr,cc],N[rr,cc])
r=z/s+o;c=x/s+o
old=np.asarray(cam['points']+[[v['x'],v['z']] for v in cam['vista']+cam['moraine']])
near=np.min(np.hypot(x[:,None]-old[:,0],z[:,None]-old[:,1]),axis=1)
eligible=(dist[rr,cc]>100)&(r>418)&(r<520)&(c>263)&(c<392)&(near>235)
rr=rr[eligible];cc=cc[eligible];x=x[eligible];z=z[eligible]
# Source relief, no images. Choose a view of a wide source-supported
# opposing relief sector: 11 rays across 70deg, 100m..650m, one fixed
# 8-heading sampling. Prefer broad vertical angular variation, not camera hunting.
radii=np.arange(100,651,25);angles=np.linspace(-35,35,11)*np.pi/180
rank=[]
for i in range(len(rr)):
 for k in range(8):
  yaw=k*np.pi/4; a=yaw+angles
  R=rr[i]-np.cos(a)[:,None]*radii[None,:]/4;C=cc[i]+np.sin(a)[:,None]*radii[None,:]/4
  support=map_coordinates(valid.astype(np.float32),[R,C],order=1,mode='constant',cval=0)>.99999
  if support.mean()<.95:continue
  H=map_coordinates(h,[R,C],order=1,mode='nearest');angle=np.arctan2(H-h[rr[i],cc[i]]-1.65,radii[None,:])
  # broad visible distant skyline versus near intercept, penalize
  # forward-only tall cliff; keep horizon in conventional field of view.
  far=np.max(angle[:,8:],axis=1);near_a=np.max(angle[:,:4],axis=1)
  if np.median(far)<.05 or np.median(far)>.45 or np.mean(far>near_a+.015)<.6:continue
  score=np.std(far)+.5*np.mean(np.maximum(far-near_a,0))+.1*support.mean()
  rank.append((float(score),i,k,float(support.mean()),float(np.median(far)),float(np.mean(far>near_a+.015))))
assert rank,'no qualified camera'
best=max(rank);score,i,k,coverage,horizon,openness=best
px,pz=float(x[i]),float(z[i]);yaw=k*np.pi/4
# Same lighting, focal length and exposure as selected scene. Camera pitch
# derived from geometric median horizon; conventional eye framing.
pitch=float(np.clip(horizon*.45,0,.16))
# Four local movement metres either side, exact triangle contact at 0.1m.
V=np.fromfile(p/'cp034-pleiades-vb.bin','<f4').reshape(-1,8);F=np.fromfile(p/'cp034-pleiades-idx.bin','<u4').reshape(-1,3);C=np.fromfile(p/'cp034-pleiades-color.bin',np.uint8).reshape(-1,4)
box=(np.abs(V[:,0]-px)<40)&(np.abs(V[:,2]-pz)<40)&(V[:,7]<.5)&(C[:,3]==0)
tris=F[box[F].all(axis=1)];T=V[tris,:3].astype(float)
A=T[:,0,[0,2]];ab=T[:,1,[0,2]]-A;ac=T[:,2,[0,2]]-A
det=ab[:,0]*ac[:,1]-ab[:,1]*ac[:,0]
assert np.all(np.abs(det)>1e-8)
def ground(x,z):
 u=np.array([x,z])-A; alpha=(u[:,0]*ac[:,1]-u[:,1]*ac[:,0])/det; beta=(ab[:,0]*u[:,1]-ab[:,1]*u[:,0])/det
 yes=(alpha>=-1e-7)&(beta>=-1e-7)&(alpha+beta<=1+1e-7)
 assert yes.any()
 yy=T[yes,0,1]+alpha[yes]*(T[yes,1,1]-T[yes,0,1])+beta[yes]*(T[yes,2,1]-T[yes,0,1]);assert np.ptp(yy)<.001
 return float(yy.mean())
def pose(t,turn=0):
 t=float(np.clip(t,-4,4));x=px+np.cos(yaw)*t;z=pz+np.sin(yaw)*t
 return {'x':float(x),'z':float(z),'eye':ground(x,z)+1.65,'yaw':yaw+turn,'pitch':pitch,'vfov':50,'roll':0,'translated_m':t}
# Split the virtual segment at every actual triangle-edge intersection.
# Entire resulting interval is inside one triangle, so piecewise-linear
# elevation is exact across continuity boundaries, not sampled rounding.
direction=np.array([np.cos(yaw),np.sin(yaw)]);centre=np.array([px,pz])
edges=np.concatenate([T[:,[a,b]][:,:,[0,2]] for a,b in [(0,1),(1,2),(2,0)]])
u=edges[:,0]-centre;e=edges[:,1]-edges[:,0]
cross=direction[0]*e[:,1]-direction[1]*e[:,0]
ok=abs(cross)>1e-9
t=np.zeros(len(edges));b=np.zeros(len(edges))
t[ok]=(u[ok,0]*e[ok,1]-u[ok,1]*e[ok,0])/cross[ok]
b[ok]=(u[ok,0]*direction[1]-u[ok,1]*direction[0])/cross[ok]
breaks=sorted(set([-4.,4.,*t[ok&(b>=-1e-7)&(b<=1+1e-7)&(t>-4)&(t<4)].tolist()]))
knots=[pose(t) for t in breaks]
samples=[pose(t) for t in np.linspace(-4,4,81)]
for a,b in zip(knots[:-1],knots[1:]):
 m=pose((a['translated_m']+b['translated_m'])/2)
 assert abs(m['eye']-(a['eye']+b['eye'])/2)<.001
residual=np.max(np.abs(np.interp([a['translated_m'] for a in samples],breaks,[a['eye'] for a in knots])-[a['eye'] for a in samples]))
assert residual<.001
dy=np.diff([v['eye'] for v in samples]);assert np.max(abs(dy))<.5
result={'scope':'Fictional optional dated scenic viewpoint test; interpolated physical mesh camera eye support only, no current conditions, real access, route, or safety claim.',
 'source':'March 23 2017 Pleiades 4m source and exact CP034, CP032 source-conditioned context; generic CC0 materials and inferred illumination, not surveyed textures',
 'selection_rule':'fixed 80m grid, 100m native source edge clearance, >235m distant from prior camera; 8 fixed headings with 11 rays 100–650m; >=95% source support and predeclared distant prominence; maximize angular variability plus near-to-distant separation; no rendered image input',
 'candidates':len(rank),'eligible_centres':len(rr),'score':score,'source_sector_support':coverage,'median_horizon_rad':horizon,'open_rays_fraction':openness,
 'virtual_motion':{'one_parameter_m':[-4,4],'actual_mesh_contact_tests':len(samples),'eye_clearance_m':1.65,'max_0_1m_step_height_change_m':float(np.max(abs(dy))), 'segment_is_not_real_route':True,'exact_mesh_segment_knots':knots,'continuous_interpolation_max_residual_m':float(residual),'samples':samples},
 'views':[pose(0),pose(-2),pose(2),pose(0,np.pi/4)],'prior_view_scope':'existing general CP034 mountain view unchanged'}
(d/'cp036-scenic-vista.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({k:v for k,v in result.items() if k!='virtual_motion'},indent=2),flush=True)
