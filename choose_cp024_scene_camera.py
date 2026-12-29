#!/usr/bin/env python3
"""Geometric virtual composition only; not real access or route. Select a
scenic camera by actual CP021 visible plane + foreground test, not rendering."""
from pathlib import Path
import json
import numpy as np
from PIL import Image,ImageDraw
p=Path(__file__).parent;v=np.fromfile(p/'lake-vb.bin','<f4').reshape(-1,8);f=np.fromfile(p/'lake-idx.bin','<u4').reshape(-1,3);r=json.loads((p/'data/cp021-lake-mesh-report.json').read_text());water=f[-r['water_triangles']:];ground=f[:-r['water_triangles']]
s=33.74669813433422;o=511;sub=8;step=s/sub;C0,C1,R0,R1=246,264,490,514;xmin=(C0-o)*s;zmin=(R0-o)*s
active=np.zeros(len(v),bool);active[np.unique(ground)]=True;C=v[:,0]/s+o;R=v[:,2]/s+o;sel=active&(C>=C0+.001)&(C<=C1-.001)&(R>=R0+.001)&(R<=R1-.001)
w,h=(C1-C0)*sub+1,(R1-R0)*sub+1;ids={}
for j in np.where(sel)[0]:
 u=(C[j]-C0)*sub;q=(R[j]-R0)*sub
 if abs(u-round(u))<.003 and abs(q-round(q))<.003:ids[(round(q),round(u))]=j
# interior raster only; no extrapolation beyond this scene region.
H=np.zeros((h,w))
for (j,i),k in ids.items():H[j,i]=v[k,1]
assert (H[1:-1,1:-1]>0).all()
H[0]=H[1];H[-1]=H[-2];H[:,0]=H[:,1];H[:,-1]=H[:,-2]
def sample(x,z):
 u=np.clip((np.asarray(x)-xmin)/step,0,w-1-1e-8);t=np.clip((np.asarray(z)-zmin)/step,0,h-1-1e-8);i=u.astype(int);j=t.astype(int);a=u-i;b=t-j
 return np.where(a+b<=1,(1-a-b)*H[j,i]+a*H[j,i+1]+b*H[j+1,i],(a+b-1)*H[j+1,i+1]+(1-a)*H[j+1,i]+(1-b)*H[j,i+1])
wv=v[np.unique(water),:];center=wv[:,[0,2]].mean(axis=0);wx0,wz0=np.floor(wv[:,[0,2]].min(axis=0))-1;wx1,wz1=np.ceil(wv[:,[0,2]].max(axis=0))+1
mask=Image.new('1',(int(wx1-wx0)+1,int(wz1-wz0)+1));draw=ImageDraw.Draw(mask)
for q in water:draw.polygon([(float(v[j,0]-wx0),float(v[j,2]-wz0)) for j in q],fill=1)
mask=np.asarray(mask);lev=r['estimated_water_surface_m']-5000
qX,qY=np.meshgrid((np.arange(96)+.5)*2/96-1,1-(np.arange(54)+.5)*2/54);unit=lambda v:np.asarray(v)/np.linalg.norm(v);rows=[]
for x in np.arange(-8816.325,-8777.,2.0):
 z=-329.0303;y=float(sample(x,z))+1.65;yaw=np.arctan2(center[0]-x,-(center[1]-z));pitch=.01;T=np.tan(np.radians(63/2))
 F=unit([np.sin(yaw)*np.cos(pitch),np.sin(pitch),-np.cos(yaw)*np.cos(pitch)]);R=unit(np.cross(F,[0,1,0]));U=np.cross(R,F)
 d=F+R*qX[...,None]*96/54*T+U*qY[...,None]*T;d/=np.linalg.norm(d,axis=-1,keepdims=True)
 t=np.where(d[...,1]<-.001,(lev-y)/d[...,1],-1.);px=x+t*d[...,0];pz=z+t*d[...,2]
 ix=np.rint(px-wx0).astype(int);iz=np.rint(pz-wz0).astype(int);ok=(t>0)&(t<650)&(ix>=0)&(ix<mask.shape[1])&(iz>=0)&(iz<mask.shape[0]);ok&=mask[np.clip(iz,0,mask.shape[0]-1),np.clip(ix,0,mask.shape[1]-1)]
 visible=ok.copy()
 for frac in np.linspace(.02,.98,60):
  xx=x+d[...,0]*t*frac;zz=z+d[...,2]*t*frac;ey=y+d[...,1]*t*frac;visible&=~(sample(xx,zz)>ey+.015)
 near=np.zeros(t.shape,bool)
 for tt in np.linspace(.2,15,70):
  xx=x+d[...,0]*tt;zz=z+d[...,2]*tt;ey=y+d[...,1]*tt;near|=(sample(xx,zz)>ey+.015)
 row={'x':float(x),'z':float(z),'eye':y,'visible_water_fraction':float(visible.mean()),'foreground_within_15m_fraction':float(near.mean())};rows.append(row)
qualified=[r for r in rows if r['visible_water_fraction']>=.10 and r['foreground_within_15m_fraction']>=.15]
assert qualified,'No compositional candidate meets predeclared coverage'
sel=qualified[0]
# Same geometry and same exact eye coordinate between plain/detail frames;
# report sub-decimeter differences to authored fine terrain rather than
# adjusting the scene for framing.
a=np.load(p/'cp024-shore-height.npz');fine=a['Y'];fx=float(a['xmin']);fz=float(a['zmin']);fs=float(a['step'])
detail=json.loads((p/'data/cp024-shore-report.json').read_text());dv=np.fromfile(p/'cp024-shore-vb.bin','<f4').reshape(-1,8);df=np.fromfile(p/'cp024-shore-idx.bin','<u4').reshape(-1,3);rv=dv[np.unique(df[detail['rock_first_triangle']:detail['rock_first_triangle']+detail['rock_triangles']]),:3]
views=[]
for dz in [0.,2.,-2.]:
 x=sel['x'];z=sel['z']+dz;y=float(sample(x,z))+1.65;u=(x-fx)/fs;t=(z-fz)/fs;i,j=int(u),int(t);a,b=u-i,t-j
 q=float((1-a-b)*fine[j,i]+a*fine[j,i+1]+b*fine[j+1,i] if a+b<=1 else (a+b-1)*fine[j+1,i+1]+(1-a)*fine[j+1,i]+(1-b)*fine[j,i+1])
 nearest=float(np.min(np.hypot(rv[:,0]-x,rv[:,2]-z)))
 assert abs(y-q-1.65)<.12 and nearest>.4
 views.append({'x':x,'z':z,'eye':y,'yaw':float(np.arctan2(center[0]-x,-(center[1]-z))),'pitch':.01,'vfov':63,'translated_m':abs(dz),'baseline_eye_clearance_m':1.65,'candidate_eye_clearance_m':y-q,'nearest_rendered_scan_vertex_horizontal_m':nearest,'virtual_scenic_only':True})
report={'views':views,'screen_geometry':'96×54 central projected rays; source CP021 water mesh rasterized at 1m; actual piecewise ground interpolation, 60 ray path tests to water, 70 near depth samples. Approximate composition, not safety or real route.','criterion':'Farthest west fixed x sample with >10% visible water and >15% close foreground. Exact same pitch/FOV, no screenshots used.','candidates':rows,'selected':sel}
(p/'data/cp024-camera-screen.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
