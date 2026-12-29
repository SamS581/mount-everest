#!/usr/bin/env python3
"""Dated visual reconstruction. Never a surveyed lake depth or access route."""
from pathlib import Path
import json,hashlib,base64
import numpy as np
from osgeo import gdal
from scipy.ndimage import label,binary_dilation,binary_erosion
from PIL import Image
r=Path(__file__).parent; d=r/'data'; cache=d/'satellite-cache'
dates=['2024-10-28','2024-11-07','2024-11-17']; masks=[]; colors=[]; hashes={}
for date in dates:
 arr=[];hashes[date]={}
 for k in ['green','nir','scl','visual']:
  f=cache/f'cp017-native-{date}-{k}.tif';hashes[date][k]=hashlib.sha256(f.read_bytes()).hexdigest();arr.append(gdal.Open(str(f)).ReadAsArray().astype(float))
 g,n,s,v=arr
 # Raw DN thresholds deliberately preserve below-zero offset-corrected
 # water NIR (not asserted physically negative reflectance). SCL is 20m.
 masks.append((s==6)&(g>1100)&(n<900)&(v[1]-v[0]>20)&(v[1]-v[2]>8));colors.append(v)
labels,num=label(masks[0]&masks[1]); area=np.bincount(labels.ravel());area[0]=0
q=labels==int(np.argmax(area));region=binary_dilation(q,iterations=6)
train=[m&region for m in masks[:2]];held=masks[2]&region
iou=lambda a,b:float((a&b).sum()/(a|b).sum())
y,x=np.where(q);x0,x1=x.min()-8,x.max()+9;y0,y1=y.min()-8,y.max()+9
report={'credit':'Contains modified Copernicus Sentinel data 2024','source':'data/cp017-native-acquisition.json','dates_training':dates[:2],'date_wholly_held':dates[2],'raw_rule':'SCL=6, green DN>1100, NIR DN<900, TCI G-R>20 and G-B>8; largest connected component of two training date intersection chosen before held comparison','hashes':hashes,'grid_to_DEM':'c=220+(u+.5)*.3; r=410+(v+.5)*.3; local DEM 33.74669813433422m','footprint_extent_pixels':[int(x0),int(y0),int(x1),int(y1)],'support_count':int(q.sum()),'approx_area_m2':float(q.sum()*(33.74669813433422*.3)**2),'train_counts':[int(a.sum()) for a in train],'train_iou':iou(*train),'whole_held_count':int(held.sum()),'held_intersection_recall':float((held&q).sum()/q.sum()),'held_iou':iou(q,held),'train_tci_median':[np.median(v[:,q],axis=1).tolist() for v in colors[:2]],'mask_base64':base64.b64encode(q[y0:y1,x0:x1].astype(np.uint8)).decode(),'limitations':'Only a late-2024 observation; not today’s condition. Common-grid optical footprint, not independently mapped bank line or depth. Geographic continuity between optical cells and coarse DEM is uncertain. No actual access/route recommendation.'}
(d/'cp021-pond-footprint.json').write_text(json.dumps(report,indent=2)+'\n')
proof=[]
for v in colors:
 a=np.moveaxis(v[:,y0:y1,x0:x1].astype(np.uint8),0,-1);proof.append(Image.fromarray(a).resize((a.shape[1]*4,a.shape[0]*4),Image.Resampling.NEAREST))
P=Image.new('RGB',(sum(p.width for p in proof),proof[0].height))
for k,p in enumerate(proof):P.paste(p,(k*p.width,0))
P.save(r/'proof/CP021-source-three-dates.png')
print({k:v for k,v in report.items() if k not in ('hashes','mask_base64')})
