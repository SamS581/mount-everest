#!/usr/bin/env python3
"""Frozen inferred generic sub-grid lithic field on exact qualified source.
No actual rocks/route/access claims, no mesh build or renderer."""
from pathlib import Path
import numpy as np,json,re,base64,hashlib,time
from scipy.ndimage import map_coordinates,distance_transform_edt
from osgeo import gdal
from pyproj import Transformer
p=Path('.');d=p/'data'
s=(p/'prepare_cp036_scenic_vista.py').read_text()
exec(compile(s[s.index('from pathlib import Path'):s.index('# deterministic grid')],'<CP034 exact terrain source scope>','exec'),globals())
acq=json.load(open(d/'cp078-scl-acquisition.json'));classes=[]
for row in acq['crops']:
 f=p/row['path'];assert hashlib.sha256(f.read_bytes()).hexdigest()==row['sha256'];ds=gdal.Open(str(f));classes.append(ds.ReadAsArray());cg=ds.GetGeoTransform()
bare=np.logical_and.reduce([a==5 for a in classes]);assert bare.sum()==acq['three_date_bare_cells']
margin=distance_transform_edt(np.pad(bare,1))[1:-1,1:-1]*20
source_bare=bare&(margin>=20)
rep=json.load(open(d/'cp038-mixed-surface-report.json'));V=rep['views'];C=np.array([V[0]['x'],V[0]['z']]);lod=json.load(open(d/'lod-report.json'));st=lod['step_m'];o=lod['origin_px']
bounds=json.load(open(d/'satellite-acquisition.json'))['grid']['bounds'];merc=(bounds[2]-bounds[0])/1024;tf=Transformer.from_crs(3857,32645,always_xy=True)
def coords(x,z):
 c=x/st+o;r=z/st+o;E,N=tf.transform(bounds[0]+(c+.5)*merc,bounds[3]-(r+.5)*merc)
 return E,N
def source(x,z):
 E,N=coords(x,z);u=(E+Xoff-gt[0])/4-.5;v=(N+Yoff-gt[3])/-4-.5
 ok=map_coordinates(valid.astype(np.float32),[v,u],order=1,mode='constant',cval=0)>.99999
 near=map_coordinates(dist,[v,u],order=1,mode='constant',cval=0)>=18
 cu=(E-cg[0])/20-.5;cv=(cg[3]-N)/20-.5
 cl=map_coordinates(source_bare.astype(np.uint8),[cv,cu],order=0,mode='constant',cval=0)>0
 return ok&near&cl,map_coordinates(h,[v,u],order=1,mode='constant',cval=np.nan)
# Genuine CP019 portable scan source, exact source bytes and attribution.
H=(p/'everest.html').read_bytes();assert hashlib.sha256(H).hexdigest()=='a48e13428cf55b46776655e452b90413c965c607e9a5acbdc3b708447f2012fb'
R=json.loads(re.search(rb'<script id="terrain-data" type="application/json">([\s\S]*?)</script>',H)[1])['rockScans']
names=['rock_07','rock_09','stone_01'];assets={}
for n in names:
 v=R[n];lods=v['lods'];assets[n]=dict(source=v['source'],authors=v['authors'],lods={})
 for q in ['fine','medium','coarse']:
  a=lods[q];fields={}
  for k in ['position','normal','color_ao','indices']:
   b=base64.b64decode(a[k]['b64']);assert hashlib.sha256(b).hexdigest()==a[k]['sha256'];fields[k]=dict(sha256=a[k]['sha256'],bytes=len(b))
  assets[n]['lods'][q]=dict(vertices=a['vertices'],triangles=a['triangles'],fields=fields)
(d/'cp078-rock-assets.json').write_text(json.dumps(assets,indent=2))
# World-fixed 1.85m strata, jitter ±.14m ensures min centre separation
# >1.57m, >largest 1.30m long diameter. Generic illustrative scree;
# no surveyed lithology/placement/footing. Independent fixed RNG.
rng=np.random.default_rng(782607);g=np.arange(-88,88.01,1.85);xx,zz=np.meshgrid(g,g);P=np.stack([xx.ravel(),zz.ravel()],axis=1)+rng.uniform(-.65,.65,(xx.size,2))+C
radius=np.linalg.norm(P-C,axis=1)
diam=np.clip(np.exp(rng.normal(np.log(.58),.40,len(P))),.22,1.30)
typ=rng.integers(0,3,len(P));yaw=rng.uniform(0,2*np.pi,len(P));embed=rng.uniform(.14,.28,len(P))
# Radius≤85m material scope and full 3-date bare native source around
# centre AND footprint radius. No location is a suggested human route.
use=(radius<=85)&(radius>=3)
for angle in np.arange(8)*np.pi/4:
 a=P[:,0]+np.cos(angle)*diam*.58;b=P[:,1]+np.sin(angle)*diam*.58
 ok,_=source(a,b);use&=ok
ok,Y=source(P[:,0],P[:,1]);use&=ok&np.isfinite(Y)
P=P[use];diam=diam[use];typ=typ[use];yaw=yaw[use];embed=embed[use];Y=Y[use]
# Check source-scale slope locally, coarse measured macro only; reject
# near-vertical geometry intended to avoid impossible rock contacts.
_,a=source(P[:,0]+2,P[:,1]);_,b=source(P[:,0]-2,P[:,1]);_,c=source(P[:,0],P[:,1]+2);_,e=source(P[:,0],P[:,1]-2)
slope=np.hypot((a-b)/4,(c-e)/4);q=np.isfinite(slope)&(slope<.85)
P=P[q];diam=diam[q];typ=typ[q];yaw=yaw[q];embed=embed[q];Y=Y[q]
# Physical nonoverlap, not a camera-fit term. Same original distribution,
# more irregular world-fixed positions. Random deterministic priorities.
from scipy.spatial import cKDTree
tree=cKDTree(P);accepted=np.zeros(len(P),bool)
for i in rng.permutation(len(P)):
 j=np.array(tree.query_ball_point(P[i],1.60),dtype=int);j=j[accepted[j]]
 if len(j) and np.any(np.linalg.norm(P[j]-P[i],axis=1)<.58*(diam[j]+diam[i])+.05):continue
 accepted[i]=True
P=P[accepted];diam=diam[accepted];typ=typ[accepted];yaw=yaw[accepted];embed=embed[accepted];Y=Y[accepted]
assert cKDTree(P).query_pairs(r=0.05)==set()

# Native source proxy model heights, actual chosen contacts will be verified
# on exact CP038 triangulation after reconstruction. Relative source anchor.
_,hc=source(C[:1],C[1:]);height=Y-hc[0]+V[0]['eye']-1.65
# Bounded projected support preflight; no visibility claim. Use actual
# approximate camera projection + rock bounding ellipse, no image selection.
W,Hh=400,225;f=Hh/(2*np.tan(np.deg2rad(25)))
rows=[]
for j,v in enumerate(V):
 E=np.array([v['x'],v['eye'],v['z']]);F=np.array([np.sin(v['yaw'])*np.cos(v['pitch']),np.sin(v['pitch']),-np.cos(v['yaw'])*np.cos(v['pitch'])]);Rt=np.cross(F,[0,1,0]);Rt/=np.linalg.norm(Rt);Up=np.cross(Rt,F)
 Q=np.stack([P[:,0],height+diam*.24,P[:,1]],axis=1)-E;z=Q@F;u=f*(Q@Rt)/np.maximum(z,.1)+W/2;w=Hh/2-f*(Q@Up)/np.maximum(z,.1)
 rx=f*diam*.5/np.maximum(z,.1);ry=f*diam*.27/np.maximum(z,.1)
 good=(z>2)&(u+rx>=0)&(u-rx<W)&(w+ry>=0)&(w-ry<Hh)&(rx>=.5)
 grid=np.zeros((Hh,W),bool)
 for k in np.flatnonzero(good):
  x0=max(0,int(np.floor(u[k]-rx[k])));x1=min(W,int(np.ceil(u[k]+rx[k]+1)));y0=max(0,int(np.floor(w[k]-ry[k])));y1=min(Hh,int(np.ceil(w[k]+ry[k]+1)))
  yy,xx=np.mgrid[y0:y1,x0:x1];grid[y0:y1,x0:x1]|=((xx-u[k])/max(rx[k],.3))**2+((yy-w[k])/max(ry[k],.3))**2<=1
 rows.append(dict(view=j+1,prospective_in_frame_scans=int(good.sum()),projected_union_fraction_upper_proxy=float(grid.mean()),median_apparent_long_extent_px=float(np.median(2*rx[good])) if good.any() else 0.))
# Gate only preliminary visual support size (ignores actual occlusion); actual
# native rock identity mask required later. Do not inflate sizes to pass.
gate=bool(len(P)>0 and len(P)<=3000 and all(r['projected_union_fraction_upper_proxy']>=.015 and r['prospective_in_frame_scans']>=40 for r in rows))
positions=[dict(x=float(a[0]),z=float(a[1]),max_plan_extent_m=float(b),prototype=names[int(c)],world_yaw=float(e),embedding_fraction=float(f)) for a,b,c,e,f in zip(P,diam,typ,yaw,embed)]
res=dict(scope='Inferred world-fixed generic scanned rock field on existing independently qualified bare terrain; no measured rock placement/lithology/access/current. Prospective projection upper proxy ignores occlusion, actual validation later; source H is distinct dated 2017 and optical three-date 2024.',placement_seed=782607,grid_m=1.85,world_jitter_m=.65,strict_footprint_separation=True,max_extent_m=1.30,eligible_positions=len(P),source_bare_native_cells=int(source_bare.sum()),three_date_bare_cells=int(bare.sum()),source_qualified_all_footprint_checks=True,minimum_camera_radius_model_m=3,maximum_radius_model_m=85,model_scope='fixed 2017 coarse geometry unchanged and generic sub-grid inferred details only',projection_gate='all four existing CP038 fixed/translated/turned source-proxy projected ellipse union >=1.5%, at least40 scans; upper bound only, actual occlusion to be verified; no post-hoc scaling',views=rows,gate=gate,positions=positions)
(d/'cp078-stochastic-rock-field-plan.json').write_text(json.dumps(res,indent=2));print(json.dumps({k:v for k,v in res.items() if k!='positions'},indent=2))
