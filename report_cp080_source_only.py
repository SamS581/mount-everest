#!/usr/bin/env python3
"""Light exact prior CP038 triangle vs dated native source snow-scope audit.
No geometry edit, native render, local snow/current condition or access claim.
2024 optical class is context only; terrain March2017 source is dated."""
from pathlib import Path
import json,hashlib,resource,time,numpy as np
from scipy.ndimage import map_coordinates,distance_transform_edt
from scipy.spatial import cKDTree
from pyproj import Transformer
p=Path('.');d=p/'data';start=time.monotonic()
# Predeclared gate: source visible qualified snow≥15% each fixed forward
# view; after a common relative height subtraction only, actual old
# triangle native pattern errors p95≥1m and ≥10% anchors >1m,
# source adjacent paired slope error RMS≥.25m/m. No correction if insufficient.
sp=(p/'prepare_cp078_stochastic_field.py').read_text();i=sp.index('s=(p/');j=sp.index('# Genuine CP019 portable')
exec(compile(sp[i:j],'<dated native source scope>', 'exec'),globals())
snow=np.logical_and.reduce([a==11 for a in classes]);assert snow.sum()==81
snow_margin=distance_transform_edt(np.pad(snow,1))[1:-1,1:-1]*20
def native(x,z):
 E,N=coords(x,z);u=(E+Xoff-gt[0])/4-.5;v=(N+Yoff-gt[3])/-4-.5
 h0=map_coordinates(h,[v,u],order=1,mode='constant',cval=np.nan)
 ok=(map_coordinates(valid.astype(np.float32),[v,u],order=1,mode='constant',cval=0)>.99999)&np.isfinite(h0)
 return E,N,h0,ok
def qualified(x,z):
 E,N,h0,q=native(x,z);u=(E+Xoff-gt[0])/4-.5;v=(N+Yoff-gt[3])/-4-.5
 q&=map_coordinates(dist,[v,u],order=1,mode='constant',cval=0)>=18
 cu=(E-cg[0])/20-.5;cv=(cg[3]-N)/20-.5
 q&=map_coordinates(snow_margin,[cv,cu],order=0,mode='constant',cval=0)>=20
 return q
# Source-only complete rays at frozen three virtual camera poses.
w,hp=80,45;yy,xx=np.indices((hp,w));q=(xx.ravel()+.5-w/2)/(hp/2);v=(hp/2-yy.ravel()-.5)/(hp/2);tan=np.tan(np.deg2rad(25))
rows=[];hits=[]
for i,view in enumerate(V[:3]):
 E0,N0,hh,ok=native(np.array([view['x']]),np.array([view['z']]));assert ok[0]
 F=np.array([np.sin(view['yaw'])*np.cos(view['pitch']),np.sin(view['pitch']),-np.cos(view['yaw'])*np.cos(view['pitch'])]);R=np.cross(F,[0,1,0]);R/=np.linalg.norm(R);U=np.cross(R,F)
 ray=F[None,:]+q[:,None]*tan*R+v[:,None]*tan*U;ray/=np.linalg.norm(ray,axis=1)[:,None]
 xyz=np.array([view['x'],float(hh[0])+1.65,view['z']]);alive=np.ones(len(ray),bool);last=1.65*np.ones(len(ray));pts=[]
 for t in np.arange(.5,160.51,1.):
  ids=np.flatnonzero(alive)
  if not len(ids):break
  P=xyz+ray[ids]*t;ee,nn,g,ok=native(P[:,0],P[:,2]);alive[ids[~ok]]=False
  gap=P[:,1]-g;f=(last[ids]>=0)&(gap<0)&ok;ff=ids[f]
  if len(ff):
   a=last[ff]/(last[ff]-gap[f]);Q=xyz+ray[ff]*(t-1+a[:,None]);good=qualified(Q[:,0],Q[:,2]);E,N=coords(Q[good,0],Q[good,2]);pts.extend(np.column_stack([E,N]).tolist());alive[ff]=False
  last[ids[ok]]=gap[ok]
 pts=np.array(pts);hits.append(pts);rows.append(dict(view=i+2,qualified_snow_first_hit_pixels=len(pts),fraction=len(pts)/(w*hp)))
allh=np.vstack(hits);assert len(allh)>0
# Native source centers ≤8m from a source-only visible confirmed snow ray.
G,N=np.meshgrid(gt[0]+(np.arange(h.shape[1])+.5)*4-Xoff,gt[3]-(np.arange(h.shape[0])+.5)*4-Yoff)
d2=cKDTree(allh);near=(G>=allh[:,0].min()-10)&(G<=allh[:,0].max()+10)&(N>=allh[:,1].min()-10)&(N<=allh[:,1].max()+10)&valid&(dist>=18)
rr,cc=np.where(near);Q=np.column_stack([G[rr,cc],N[rr,cc]]);ds,_=d2.query(Q);keep=ds<=8;rr=rr[keep];cc=cc[keep];Q=Q[keep]
tr=Transformer.from_crs(32645,3857,always_xy=True);xx,yy=tr.transform(Q[:,0],Q[:,1]);x=((xx-bounds[0])/merc-.5-o)*st;z=((bounds[3]-yy)/merc-.5-o)*st
ok=qualified(x,z);rr=rr[ok];cc=cc[ok];x=x[ok];z=z[ok];report=dict(scope="Same exact frozen CP080 source-only visible snow and source anchor count, no previous mesh load or geometry update.",views=rows,native_qualified_visible_anchor_count=len(x),strict_anchor_count_required=101,gate=bool(len(x)>100),elapsed_s=time.monotonic()-start,peak_rss_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
(d/'cp080-source-count-report.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
