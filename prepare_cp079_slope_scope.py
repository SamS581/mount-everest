#!/usr/bin/env python3
"""Light source-only visibility and single analog placement preflight.
Virtual scene proof only; no real-world route/conditions or safe terrain."""
from pathlib import Path
import json,numpy as np
from scipy.ndimage import map_coordinates
p=Path('.');d=p/'data'
fit=json.load(open(d/'cp079-scan/gradient-scale-report.json'));assert fit['gate']
# Exact existing four scoped camera and acquisition/independent source support.
sp=(p/'prepare_cp078_stochastic_field.py').read_text();i=sp.index('s=(p/');j=sp.index('# Genuine CP019 portable')
exec(compile(sp[i:j],'<CP078 frozen native and bare support>','exec'),globals())
V=rep['views'];C=V[0]
# Coarse ray screen, fixed 80×45 central pixel directions, exact historical
# virtual pose, vertical proxy anchored to source height at camera eye.
# Near first intersections only if complete native source segment known;
# source map projection, not actual triangulated visibility or rendering.
w,hp=80,45;yy,xx=np.indices((hp,w));q=(xx.ravel()+.5-w/2)/(hp/2);v=(hp/2-yy.ravel()-.5)/(hp/2);tan=np.tan(np.deg2rad(25))
def native(x,z):
 E,N=coords(x,z);uu=(E+Xoff-gt[0])/4-.5;vv=(N+Yoff-gt[3])/-4-.5
 g=map_coordinates(h,[vv,uu],order=1,mode='constant',cval=np.nan)
 ok=(map_coordinates(valid.astype(np.float32),[vv,uu],order=1,mode='constant',cval=0)>.99999)&np.isfinite(g)
 return E,N,g,ok
rows=[];allhits=[]
for index,view in enumerate(V):
 E0,N0,h0,ok0=native(np.array([view['x']]),np.array([view['z']]));assert ok0[0]
 F=np.array([np.sin(view['yaw'])*np.cos(view['pitch']),np.sin(view['pitch']),-np.cos(view['yaw'])*np.cos(view['pitch'])])
 R=np.cross(F,[0,1,0]);R/=np.linalg.norm(R);U=np.cross(R,F)
 ray=F[None,:]+q[:,None]*tan*R+v[:,None]*tan*U;ray/=np.linalg.norm(ray,axis=1)[:,None]
 xyz=np.array([view['x'],float(h0[0])+1.65,view['z']])
 alive=np.ones(len(ray),bool);hit=np.zeros(len(ray),bool);last=1.65*np.ones(len(ray));points=np.full((len(ray),2),np.nan);good=np.zeros(len(ray),bool)
 for t in np.arange(.5,220.51,1.):
  ids=np.flatnonzero(alive); 
  if not len(ids):break
  P=xyz+ray[ids]*t;ee,nn,z0,valid0=native(P[:,0],P[:,2])
  bad=~valid0;alive[ids[bad]]=False
  gap=P[:,1]-z0;found=(last[ids]>=0)&(gap<0)&valid0
  ff=ids[found]
  if len(ff):
   # Fixed fine interpolation of first ray hit.
   f=last[ff]/(last[ff]-gap[found]);Q=xyz+ray[ff]*(t-1+f[:,None]);ok,_=source(Q[:,0],Q[:,2]);ee2,nn2=coords(Q[:,0],Q[:,2]);points[ff]=np.column_stack([ee2,nn2]);good[ff]=ok;hit[ff]=True;alive[ff]=False
  last[ids[valid0]]=gap[valid0]
 rows.append(dict(view=index+2,native_first_hit_pixels=int(hit.sum()),confirmed_bare_first_hit_pixels=int(good.sum()),confirmed_bare_fraction=float(good.mean())))
 allhits.append(points[good])
# Candidate placement in actual native UTM axis frame, one one-to-one 90m
# source image square, no rotations or stretching. Snap lower native
# sample anchor to 4m posting. Exclude 4m fade perimeter. Select only from
# source-only ray evidence, not RGB images, no camera movement.
allp=np.vstack(allhits[:3]);assert len(allp)>0
emin,nmin=allp.min(0)-90;emax,nmax=allp.max(0)
# Coordinates are in transformed UTM before source horizontal shift.
e0=gt[0]+2-Xoff;n0=gt[3]-2-Yoff
es=np.arange(np.floor((emin-e0)/4),np.ceil((emax-e0)/4)+1)*4+e0
ns=np.arange(np.floor((nmin-n0)/4),np.ceil((nmax-n0)/4)+1)*4+n0
rank=[]
for x in es:
 for y in ns:
  c=[int(((a[:,0]>=x+4)&(a[:,0]<=x+86)&(a[:,1]>=y+4)&(a[:,1]<=y+86)).sum()) for a in allhits]
  rank.append((min(c[:3]),sum(c[:3]),c[3],-float(x),-float(y),c))
best=max(rank);x=-best[3];y=-best[4];counts=best[5];fractions=np.array(counts)/(w*hp)
gate=bool((fractions[:3]>=.10).all())
rep2=dict(scope='Source-only approximate first ray hits/one generic 90m analog square, same exact virtual camera directions, not geometric mesh or RGB. Native source class and local vertical anchor proxy, no actual access/current conditions.',resolution=[w,hp],max_ray_distance_m=220.5,source_only_full_native_ray_required=True,prior_scope_rows=rows,analog_width_m=90,exact_native4m_lower_anchor=True,perimeter_fade_m=4,coverage_gate_minimum_fraction_each_forward_and_translated=.10,preflight_fractions=fractions.tolist(),gate=gate,placement_utm_lower_corner=[x,y],candidates=len(rank))
(d/'cp079-slope-scope-private.json').write_text(json.dumps(rep2,indent=2));r={k:v for k,v in rep2.items() if k!='placement_utm_lower_corner'};r['private_plan_sha256']=__import__('hashlib').sha256((d/'cp079-slope-scope-private.json').read_bytes()).hexdigest();(d/'cp079-slope-scope-summary.json').write_text(json.dumps(r,indent=2));print(json.dumps(r,indent=2))
