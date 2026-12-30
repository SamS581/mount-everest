#!/usr/bin/env python3
"""Fictional high-peak panorama at maximum existing model vertex.
Not actual surveyed Everest summit, current conditions, ascent instructions or route.
"""
from pathlib import Path
import numpy as np,json,hashlib
p=Path(__file__).parent;d=p/'data'
V=np.fromfile(p/'cp038-mixed-vb.bin','<f4').reshape(-1,8);F=np.fromfile(p/'cp038-mixed-idx.bin','<u4').reshape(-1,3);C=np.fromfile(p/'cp038-mixed-color.bin',np.uint8).reshape(-1,4)
# Highest existing vertex, no attempt to force actual surveyed peak altitude.
peak=np.argmax(np.where((V[:,7]==0)&(C[:,3]==0),V[:,1],-1.e8));px,y,pz=map(float,V[peak,:3])
box=(abs(V[:,0]-px)<80)&(abs(V[:,2]-pz)<80)&(V[:,7]==0)&(C[:,3]==0);T=V[F[box[F].all(axis=1)],:3].astype(float)
A=T[:,0,[0,2]];ab=T[:,1,[0,2]]-A;ac=T[:,2,[0,2]]-A;det=ab[:,0]*ac[:,1]-ab[:,1]*ac[:,0]
assert abs(det).min()>0
def ground(x,z):
 u=np.array([x,z])-A;a=(u[:,0]*ac[:,1]-u[:,1]*ac[:,0])/det;b=(ab[:,0]*u[:,1]-ab[:,1]*u[:,0])/det
 ok=(a>=-1e-7)&(b>=-1e-7)&(a+b<=1+1e-7);assert ok.any()
 yy=T[ok,0,1]+a[ok]*(T[ok,1,1]-T[ok,0,1])+b[ok]*(T[ok,2,1]-T[ok,0,1]);assert np.ptp(yy)<.001
 return float(yy.mean())
def pose(t,yaw):
 x=px+t;z=pz;return dict(x=x,z=z,eye=ground(x,z)+1.65,yaw=yaw,pitch=-.18,vfov=50,roll=0,translated_m=t)
views=[pose(0,k*np.pi/4) for k in range(8)]+[pose(2,0),pose(-2,np.pi)]
samples=[pose(t,0) for t in np.linspace(-4,4,81)]
rep={'scope':'Fictional sky-high panorama at highest existing geographic model vertex, not surveyed actual Everest summit, no current conditions/access/route. Views centered and translated in render-space only.','highest_existing_model_elevation_m':y+5000,'official_joint_2020_snow_height_m':8848.86,'measured_vs_displayed_difference_m':8848.86-(y+5000),'official_source':'https://mofa.gov.np/wp-content/uploads/2022/01/Annual-Report-2078-Final-A.pdf#page=142','views':views,'contact_samples':samples,'camera_eye_clearance_m':1.65,'frozen_camera_orientation':'8 fixed 45-degree compass sectors, yaw 0..315 degrees, pitch -0.18, 50deg vertical FOV; 2m positive/negative local translated proof.'}
(d/'cp040-peak-baseline.json').write_text(json.dumps(rep,indent=2)+'\n');print('model peak',y+5000,'contact tests',len(samples))
