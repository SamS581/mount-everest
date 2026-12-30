#!/usr/bin/env /usr/bin/python3
"""Frozen historical class & separate three-date optical support audit for
scene-space viewing rays. Not routes, pixel truth, geology/current ice."""
from pathlib import Path
import json,numpy as np,base64,hashlib
from osgeo import gdal
from scipy.ndimage import map_coordinates
p=Path(__file__).parent;d=p/'data';q=json.load(open(d/'cp043-glacier-views.json'))['views'][0]
G=json.load(open(d/'glacier-context-material.json'));raw=base64.b64decode(G['b64']);assert hashlib.sha256(raw).hexdigest()==G['sha256'];A=np.frombuffer(raw,np.uint8).reshape(G['height'],G['width'],3).astype(float)
b=json.load(open(d/'satellite-acquisition.json'))['grid']['bounds'];L=json.load(open(d/'lod-report.json'));s=L['step_m'];o=L['origin_px'];m=(b[2]-b[0])/1024
r=np.arange(0,2400,20);a=q['yaw']+np.linspace(-.6,.6,11);X=q['x']+np.sin(a)[:,None]*r;Z=q['z']-np.cos(a)[:,None]*r
Y=(Z/s+o-530)/240+.5;U=(X/s+o-340)/240+.5
coords=[Y*G['height']-.5,U*G['width']-.5]
hist=[map_coordinates(A[:,:,i],coords,order=1,mode='constant',cval=0) for i in (0,1)]
# Independent optical dates are context, no matching photo color or model fit.
E=b[0]+(X/s+o+.5)*m;N=b[3]-(Z/s+o+.5)*m
meta=json.load(open(d/'cp017-native-acquisition.json')); dates={}
for dt in ['2024-10-28','2024-11-07','2024-11-17']:
 f=d/'satellite-cache'/f'cp017-native-{dt}-scl.tif';sha=hashlib.sha256(f.read_bytes()).hexdigest();assert sha==meta['dates'][dt]['bands']['scl']['sha256']
 D=gdal.Open(str(f));g=D.GetGeoTransform();u=(E-g[0])/g[1]-.5;v=(N-g[3])/g[5]-.5;dates[dt]=map_coordinates(D.ReadAsArray(),[v,u],order=0,mode='constant',cval=0)
report=[]
for name,a,b in [('near',0,5),('mid',5,30),('far',30,120)]:
 sel=(slice(None),slice(a,b));H=hist[1][sel]>128
 report.append({'band':name,'samples':int(H.size),'historical_outline_positive':int((hist[0][sel]>128).sum()),'historical_debris_positive':int(H.sum()),'dates':{dt:{'all_bare':int((A[sel]==5).sum()),'all_snow':int((A[sel]==11).sum()),'historic_debris_bare':int(((A[sel]==5)&H).sum()),'historic_debris_snow':int(((A[sel]==11)&H).sum())} for dt,A in dates.items()}})
q={'scope':'Scene viewing ray planimetric samples, not actual visible pixel/independent survey; historical classes 1999–2017 separate from variable 2024 native SCL20m. Viewing samples are not a physical route.','ray_bands':report}
(d/'cp044-source-audit.json').write_text(json.dumps(q,indent=2)+'\n');print(q)
