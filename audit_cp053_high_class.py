#!/usr/bin/env /usr/bin/python3
"""Actual source class diagnostic, no known local material truth.
Independent later date used for assessment, not candidate texture."""
import json,sys
from pathlib import Path
import numpy as np
from PIL import Image
from osgeo import gdal
p=Path(__file__).parent;d=p/'data';N=1080;L=160*33.74669813433422;gdal.UseExceptions()
a,b,h=[gdal.Open(str(d/'cp053-optical'/f'{x}-scl.tif')).ReadAsArray() for x in ['2024-10-28','2024-11-07','2024-11-17']]
atlas=np.asarray(Image.open(d/'cp053-high-source-atlas.png').convert('RGBA'),dtype=np.float32)/255
views=json.loads((d/'cp040-peak-native-views.json').read_text())['highest_views'];rows=[]
for i,view in enumerate([views[j] for j in [0,2,4]],1):
 coord=[]
 for ax in 'xyz':
  q=np.asarray(Image.open(p/f'egl-cp051-candidate-world-{ax}-view-{i}.png')).astype(np.int32);coord.append(((q[:,:,0]<<16)|(q[:,:,1]<<8)|q[:,:,2])/16-200000)
 Q=np.stack(coord,axis=-1);E=np.array([view['x'],view['eye'],view['z']]);D=np.linalg.norm(Q-E,axis=-1)
 valid=(Q[:,:,1]>-1500)&(abs(Q[:,:,0])<.90*L)&(abs(Q[:,:,2])<.90*L)&(D>350)
 X=np.clip(((Q[:,:,0]+L)/(2*L)*N).astype(int),0,N-1);Z=np.clip(((Q[:,:,2]+L)/(2*L)*N).astype(int),0,N-1)
 A=a[Z,X];B=b[Z,X];H=h[Z,X];valid&=(A==B)&np.isin(A,[5,11])&np.isin(H,[5,11])&(atlas[Z,X,3]>.8)
 baseline=np.asarray(Image.open(p/f'egl-cp053-mask-base-view-{i}.png').convert('RGB'))[:,:,0]/255
 row=dict(view=i,eligible=int(valid.sum()),held_snow=int((valid&(H==11)).sum()),held_bare=int((valid&(H==5)).sum()))
 def metrics(M):
  return dict(agreement=float(((M[valid]>.5)==(H[valid]==11)).mean()),bounded_class_error=float(abs(M[valid]-(H[valid]==11)).mean()),snow_recall=float((M[valid&(H==11)]>.5).mean()) if row['held_snow'] else None,bare_recall=float((M[valid&(H==5)]<=.5).mean()) if row['held_bare'] else None)
 row['baseline']=metrics(baseline)
 candidate=p/f'egl-cp053-mask-candidate-view-{i}.png'
 if candidate.exists():row['candidate']=metrics(np.asarray(Image.open(candidate.convert('RGB') if False else candidate).convert('RGB'))[:,:,0]/255)
 rows.append(row)
out=dict(scope='Actual depth-tested corresponding native CP051 ray positions vs later Sentinel SCL known class, separately dated. Source class 20m / terrain dates different, not precise measured material or photographic accuracy. Training class agreement and confidence gate; held class not used for atlas.',rows=rows)
(d/'cp053-actual-class-audit.json').write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2))
