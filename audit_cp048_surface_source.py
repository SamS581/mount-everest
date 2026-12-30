#!/usr/bin/env /usr/bin/python3
"""Actual visible dated optical class support on unchanged CP047 geometry.
Training only Oct28/Nov7, held Nov17 contextual date, no actual terrain survey."""
from pathlib import Path
import json,hashlib,base64,numpy as np
from PIL import Image
from osgeo import gdal
from scipy.ndimage import map_coordinates,gaussian_filter
p=Path(__file__).parent;d=p/'data';gdal.UseExceptions();meta=json.load(open(d/'cp017-native-acquisition.json'))
dates=['2024-10-28','2024-11-07','2024-11-17'];A=[]
for dt in dates:
 f=d/'satellite-cache'/f'cp017-native-{dt}-scl.tif';assert hashlib.sha256(f.read_bytes()).hexdigest()==meta['dates'][dt]['bands']['scl']['sha256'];D=gdal.Open(str(f));A.append(D.ReadAsArray());g=D.GetGeoTransform()
a,b,h=A;known=np.isin(a,[5,11])&np.isin(b,[5,11]);agree=known&(a==b)
# Only corroborated two-date labels, not measured local material fraction.
# 20m SCL post spacing; raster 800×800 on 10m scene grid was prior resampling.
mass=gaussian_filter(agree.astype(float),1.0);snow=gaussian_filter((agree&(a==11)).astype(float),1.0)/np.maximum(mass,.001)
pack=np.rint(np.stack([snow,mass,np.zeros_like(snow)],-1)*255).astype(np.uint8);raw=pack.tobytes();P={'width':pack.shape[1],'height':pack.shape[0],'sha256':hashlib.sha256(raw).hexdigest(),'b64':base64.b64encode(raw).decode(),'geotransform':g}
(d/'cp048-corroborated-surface-mask.json').write_text(json.dumps(P,separators=(',',':'))+'\n')
# Evaluate only genuine held class eligibility, not source training tuning.
H=agree&np.isin(h,[5,11]);report={'scope':'Persistent two-date SCL class agreement; held Nov17 temporally varying contextual label, not actual same-time conditions, fine geology or photo error.','train_overlap':int(known.sum()),'train_agreement':int(agree.sum()),'train_agreed_bare':int((agree&(a==5)).sum()),'train_agreed_snow':int((agree&(a==11)).sum()),'held_eligible_agreed':int(H.sum()),'held_agreement':float((a[H]==h[H]).mean()),'held_bare_agreement':float((h[H&(a==5)]==5).mean()),'held_snow_agreement':float((h[H&(a==11)]==11).mean()),'observed_class_grid':'prior native SCL20m resampled to 800×800 10.124m scene grid, no finer coverage claim','packed_sha256':P['sha256']}
# Pixel scope using actual prior main/translated and candidate turned coordinates.
B=json.load(open(d/'satellite-acquisition.json'))['grid']['bounds'];L=json.load(open(d/'lod-report.json'));s=L['step_m'];o=L['origin_px'];m=(B[2]-B[0])/1024
G=json.load(open(d/'glacier-context-material.json'));GC=np.frombuffer(base64.b64decode(G['b64']),np.uint8).reshape(G['height'],G['width'],3).astype(float)/255;Q=json.load(open(d/'cp045-harmonic-eye-report.json'))['views']
def decode(f):
 U=np.asarray(Image.open(f),dtype=np.uint32);n=(U[:,:,0]<<16)|(U[:,:,1]<<8)|U[:,:,2];return n.astype(float)/16-200000,n>0
actual=[]
for i in range(1,5):
 x,y,z=[] if False else (None,None,None);tag='world' if i<4 else 'candidate-world';v=i if i<4 else 1
 x,M=decode(p/f'egl-cp047-{tag}-x-view-{v}.png');y,_=decode(p/f'egl-cp047-{tag}-y-view-{v}.png');z,_=decode(p/f'egl-cp047-{tag}-z-view-{v}.png')
 E=B[0]+(x/s+o+.5)*m;N=B[3]-(z/s+o+.5)*m;u=(E-g[0])/g[1]-.5;r=(N-g[3])/g[5]-.5
 C=np.stack([map_coordinates(t.astype(float),[r,u],order=0,mode='constant',cval=0) for t in A])
 C0=map_coordinates(mass,[r,u],order=1,mode='constant',cval=0)
 debris=map_coordinates(GC[:,:,1],[((z/s+o-530)/240+.5)*512-.5,((x/s+o-340)/240+.5)*512-.5],order=1,mode='constant',cval=0)
 dist=np.sqrt((x-Q[i-1]['x'])**2+(y-Q[i-1]['eye'])**2+(z-Q[i-1]['z'])**2)
 candidate=M&(dist>380)&(dist<5000)&(debris<.2)&(C0>.8)&np.isin(C[0],[5,11])&(C[0]==C[1])
 held=candidate&np.isin(C[2],[5,11])
 actual.append({'view':i,'actual_terrain_pixels':int(M.sum()),'actual_candidate_broad_supported':int(candidate.sum()),'actual_candidate_bare':int((candidate&(C[0]==5)).sum()),'actual_candidate_snow':int((candidate&(C[0]==11)).sum()),'held_visible_eligible':int(held.sum()),'held_visible_agreement':float((C[0][held]==C[2][held]).mean()) if held.any() else None,'held_visible_bare_agreement':float((C[2][held&(C[0]==5)]==5).mean()) if (held&(C[0]==5)).any() else None,'held_visible_snow_agreement':float((C[2][held&(C[0]==11)]==11).mean()) if (held&(C[0]==11)).any() else None})
report['actual_visible_support']=actual;(d/'cp048-source-audit.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
