#!/usr/bin/env python3
"""Geometry-derived projected shoreline shadow/ambient contact, visual only."""
import json,hashlib
from pathlib import Path
import numpy as np
from scipy.ndimage import map_coordinates,gaussian_filter
p=Path(__file__).parent;r=json.loads((p/'data/cp024-shore-report.json').read_text());a=np.load(p/'cp024-shore-height.npz')
Y=a['Y'];xmin=float(a['xmin']);zmin=float(a['zmin']);step=float(a['step']);x0,z0,x1,z1=r['ground_bounds'];n=512;dx=(x1-x0)/n;dz=(z1-z0)/n
X,Z=np.meshgrid(x0+(np.arange(n)+.5)*dx,z0+(np.arange(n)+.5)*dz)
def ground(x,z):
 u=np.clip((x-xmin)/step,0,Y.shape[1]-1-1e-8);w=np.clip((z-zmin)/step,0,Y.shape[0]-1-1e-8);i=u.astype(int);j=w.astype(int);a=u-i;b=w-j
 return np.where(a+b<=1,(1-a-b)*Y[j,i]+a*Y[j,i+1]+b*Y[j+1,i],(a+b-1)*Y[j+1,i+1]+(1-a)*Y[j+1,i]+(1-b)*Y[j,i+1])
g=ground(X,Z);height=g.copy();v=np.fromfile(p/'cp024-shore-vb.bin','<f4').reshape(-1,8);f=np.fromfile(p/'cp024-shore-idx.bin','<u4').reshape(-1,3);rock=f[r['rock_first_triangle']:r['rock_first_triangle']+r['rock_triangles']];tri=v[rock,:3].astype(float)
# Rasterize actual scanned triangles in x,z, storing highest source rock y.
# Pixel footprint approximation only, no invented circular contact blobs.
rasterized=0
for t in tri:
 u=(t[:,0]-x0)/dx-.5;w=(t[:,2]-z0)/dz-.5;i0=max(0,int(np.ceil(u.min())));i1=min(n-1,int(np.floor(u.max())));j0=max(0,int(np.ceil(w.min())));j1=min(n-1,int(np.floor(w.max())))
 if i0>i1 or j0>j1:continue
 A=np.array([u[1]-u[0],w[1]-w[0]]);B=np.array([u[2]-u[0],w[2]-w[0]]);det=A[0]*B[1]-A[1]*B[0]
 if abs(det)<1e-8:continue
 xx,zz=np.meshgrid(np.arange(i0,i1+1)-u[0],np.arange(j0,j1+1)-w[0]);r1=(xx*B[1]-zz*B[0])/det;r2=(A[0]*zz-A[1]*xx)/det;ok=(r1>=0)&(r2>=0)&(r1+r2<=1)
 if not ok.any():continue
 yy=t[0,1]+r1*(t[1,1]-t[0,1])+r2*(t[2,1]-t[0,1]);reg=height[j0:j1+1,i0:i1+1];reg[ok]=np.maximum(reg[ok],yy[ok]);rasterized+=1
s=np.array(json.loads((p/'data/lod-report.json').read_text())['sun_east_up_south']);s/=np.linalg.norm(s);hs=s[[0,2]]/np.linalg.norm(s[[0,2]]);tan=s[1]/np.linalg.norm(s[[0,2]])
def march(dir,ts):
 horizon=np.full(g.shape,-1.)
 for t in ts:
  h=map_coordinates(height,[(Z+dir[1]*t-z0)/dz-.5,(X+dir[0]*t-x0)/dx-.5],order=1,mode='nearest')
  horizon=np.maximum(horizon,(h-g-.018)/t)
 return horizon
horizon=march(hs,np.geomspace(.08,20,40));visibility=np.clip((tan-horizon+.04)/.08,0,1);visibility=np.minimum(visibility,np.clip(1-(height-g)/.12,0,1))
amb=np.zeros(g.shape)
for angle in np.arange(8)*np.pi/4:
 q=march([np.cos(angle),np.sin(angle)],np.geomspace(.12,6,20));amb+=np.sin(np.maximum(0,np.arctan(q)))**2/8
ao=np.clip(1-.77*amb,.22,1)
# Taper to original shadow atlas outside bounded bank and above-water patch.
def sm(q):q=np.clip(q,0,1);return q*q*(3-2*q)
edge=sm(np.minimum.reduce([X-x0,x1-X,Z-z0,z1-Z])/2)*sm((g-float(a['level'])-.15)/.5)
vis=1-edge*(1-gaussian_filter(visibility,.55));oc=1-edge*(1-gaussian_filter(ao,.55))
rg=np.round(np.stack([vis,oc],axis=-1)*255).astype(np.uint8)
old=np.fromfile(p/'shadow-raster.bin','u1');assert old.size==n*n*4*2
np.r_[old,rg.ravel()].tofile(p/'cp024-shore-shadow.bin')
# Independent actual ray intersection against local scanned triangle meshes,
# stratified near each actual rock projected region. This validates proxy
# coverage, not full terrain self-shadow, and not measured local sunlight.
rng=np.random.default_rng(24025);cent=tri.mean(axis=1);q=cent[rng.choice(len(cent),size=260,replace=False)]
xy=q[:,[0,2]]+rng.uniform(-1.2,1.2,(len(q),2))
mask=(xy[:,0]>x0+2)&(xy[:,0]<x1-2)&(xy[:,1]>z0+2)&(xy[:,1]<z1-2);xy=xy[mask];origin=np.column_stack([xy[:,0],ground(xy[:,0],xy[:,1])+.03,xy[:,1]])
E1=tri[:,1]-tri[:,0];E2=tri[:,2]-tri[:,0];P=np.cross(s,E2);det=np.sum(E1*P,axis=1);good=np.abs(det)>1e-8
hits=[]
for o in origin:
 # Restrict to possible near intersections; exact Moller-Trumbore for them.
 m=good&(np.abs(cent[:,0]-o[0])<5)&(np.abs(cent[:,2]-o[2])<5)&(cent[:,1]>=o[1]-.4)
 T=o-tri[m,0];D=det[m];u=np.sum(T*P[m],axis=1)/D;Q=np.cross(T,E1[m]);w=np.sum(Q*s,axis=1)/D;t=np.sum(E2[m]*Q,axis=1)/D
 hits.append(bool(np.any((u>=0)&(w>=0)&(u+w<=1)&(t>.002)&(t<8))))
pred=map_coordinates(vis,[(xy[:,1]-z0)/dz-.5,(xy[:,0]-x0)/dx-.5],order=1,mode='nearest');truth=~np.array(hits)
out={'actual_scan_triangles':len(rock),'rasterized_triangles_hitting_grid_centers':rasterized,'atlas_resolution':n,'atlas_pixel_m':[dx,dz],'height_raster_above_ground_pixels':int((height-g>.015).sum()),'local_shadow_pixels':int((vis<.5).sum()),'local_ambient_pixels':int((oc<.85).sum()),'independent_actual_rock_ray_count':len(truth),'independent_ray_shadow_hits':int((~truth).sum()),'proxy_binary_agreement':float(((pred>.5)==truth).mean()),'proxy_visibility_MAE':float(abs(pred-truth).mean()),'prior_four_tiles_sha256':hashlib.sha256(old.tobytes()).hexdigest(),'new_shadow_atlas_sha256':hashlib.sha256(np.r_[old,rg.ravel()].tobytes()).hexdigest(),'scope':'Projected heightfield approximation from actual generic scan meshes; direct visibility ray comparison only against rock triangles. No site-measured irradiance/lighting or surveyed terrain.'}
(p/'data/cp024-contact-report.json').write_text(json.dumps(out,indent=2)+'\n');print(out)
