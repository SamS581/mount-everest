#!/usr/bin/env /usr/bin/python3
"""Diagnose visible gap artifact by exact model ray/triangle hits.
Image-selected diagnostic points, not independent terrain survey."""
from pathlib import Path
import numpy as np,json
from osgeo import gdal
from pyproj import Transformer
from scipy.ndimage import distance_transform_edt,map_coordinates
p=Path(__file__).parent;d=p/'data';q=json.load(open(d/'cp045-eye-report.json'))['views'][0];cam=np.array([q['x'],q['eye'],q['z']]);yaw,pitch=q['yaw'],q['pitch'];F=np.array([np.sin(yaw)*np.cos(pitch),np.sin(pitch),-np.cos(yaw)*np.cos(pitch)]);R=np.cross(F,[0,1,0]);R/=np.linalg.norm(R);U=np.cross(R,F);tan=np.tan(np.deg2rad(25))
V=np.fromfile(p/'cp045-near-vb.bin','<f4').reshape(-1,8);T=np.fromfile(p/'cp045-near-idx.bin','<u4').reshape(-1,3);m=(abs(V[:,0]-cam[0])<900)&(abs(V[:,2]-cam[2])<900)&(V[:,7]==0);tri=V[T[m[T].all(1)],:3].astype(float);A=tri[:,0];e1=tri[:,1]-A;e2=tri[:,2]-A;s=cam-A
D=gdal.Open(str(d/'cp045-near-dem.tif'));H=D.ReadAsArray();g=D.GetGeoTransform();B=gdal.Open(str(d/'cp045-near-aux.tif')).ReadAsArray();ok=(B[0]==1)&(B[1]>0)&(B[1]<=100);dist=distance_transform_edt(np.pad(ok,1))[1:-1,1:-1]*8
L=json.load(open(d/'lod-report.json'));step=L['step_m'];o=L['origin_px'];b=json.load(open(d/'satellite-acquisition.json'))['grid']['bounds'];merc=(b[2]-b[0])/1024;tf=Transformer.from_crs(3857,32645,always_xy=True)
out=[]
for y in [160,185,200,220,245,275,320,380]:
 for x in [465,520,575,630,685,740]:
  ray=F+(2*(x+.5)/800-1)*(800/450)*tan*R+(1-2*(y+.5)/450)*tan*U;P=np.cross(ray,e2);det=np.sum(e1*P,1);valid=abs(det)>1e-8;det=np.where(valid,det,1);u=np.sum(s*P,1)/det;Q=np.cross(s,e1);v=np.sum(Q*ray,1)/det;t=np.sum(Q*e2,1)/det;hit=valid&(u>=0)&(v>=0)&(u+v<=1)&(t>0)
  if not hit.any():continue
  T0=float(t[hit].min());pos=cam+ray*T0;E,N=tf.transform(b[0]+(pos[0]/step+o+.5)*merc,b[3]-(pos[2]/step+o+.5)*merc);c=(E-g[0])/8-.5;r=(N-g[3])/(-8)-.5
  w=float(map_coordinates(ok.astype(float),[[r],[c]],order=1,mode='constant',cval=0)[0]);dv=float(map_coordinates(dist,[[r],[c]],order=1,mode='constant',cval=0)[0]);h=float(map_coordinates(np.where(ok,H,0),[[r],[c]],order=1,mode='constant',cval=0)[0])/max(w,1e-6)+7.6582
  out.append({'pixel':[x,y],'parameter_m':T0,'model_minus_partial_supported_interpolation_proxy_m':float(pos[1]+5000-h),'source_support_bilinear':w,'source_gap_clearance_proxy_m':dv})
(d/'cp045-first-gap-diagnostic.json').write_text(json.dumps({'scope':'Image-selected model ray hits; partial supported interpolation is diagnostic, not measured truth in gaps. Raised visible mound associated with source gap taper retaining old high coarse terrain.','rays':out},indent=2)+'\n')
