#!/usr/bin/env python3
"""Regional near-native Sentinel green/NIR fine-scale contrast prior.
Two frozen source dates, wholly withheld third date. No photo projection,
measured new geometry, actual weather, or calibrated intrinsic albedo."""
import json,base64,hashlib
from pathlib import Path
import numpy as np
from scipy.ndimage import gaussian_filter,zoom
from osgeo import gdal
from PIL import Image,ImageDraw
root=Path(__file__).parent;d=root/'data';gdal.UseExceptions()
meta=json.loads((d/'cp017-native-acquisition.json').read_text());N=meta['size'];lod=json.loads((d/'lod-report.json').read_text())
def sm(a,b,x):q=np.clip((x-a)/(b-a),0,1);return q*q*(3-2*q)
def read(date,band):
 p=d/'satellite-cache'/f'cp017-native-{date}-{band}.tif';assert hashlib.sha256(p.read_bytes()).hexdigest()==meta['dates'][date]['bands'][band]['sha256']
 a=gdal.Open(str(p)).ReadAsArray();assert a.shape[-2:]==(N,N);return a if band=='scl' else a.astype(np.float32)*.0001-.1
def masked(a,w,sd):
 return gaussian_filter(a*w,sd)/np.maximum(gaussian_filter(w,sd),.001)
def fields(date):
 g=read(date,'green');n=read(date,'nir');s=read(date,'scl')
 valid=np.isin(s,[2,4,5,11])&(g>.025)&(n>.025)&(g<1.55)&(n<1.55)
 W=valid.astype(np.float32);conf=W*sm(.025,.070,g)*sm(.025,.070,n)
 L=np.log(np.maximum(g,.025));M=np.log(np.maximum(n,.025))
 F=L-masked(L,W,4.5);Q=M-masked(M,W,4.5)
 # Suppress radiometric/invalid edges: both spectral channels should broadly
 # corroborate the same fine texture direction, not force exact ratios.
 conf*=sm(.45,.93,gaussian_filter(W,4.5))
 F=np.clip(F,-.95,.75);Q=np.clip(Q,-.95,.75)
 conf*=np.where(F*Q>=0,1,.35)*np.exp(-np.abs(F-Q)/.65)
 return dict(F=F,Q=Q,W=W,C=conf)
dates=['2024-10-28','2024-11-07','2024-11-17'];a,b,h=[fields(x) for x in dates]
# Completely train-only corroboration and bounded amplitude. Higher
# difference can indicate changing snow, sun/shadow or noise; reduce weight.
agreement=np.exp(-np.abs(a['F']-b['F'])/.30)*np.where(a['F']*b['F']>=0,1,.30)
conf=np.sqrt(a['C']*b['C'])*agreement
value=(a['F']*a['C']+b['F']*b['C'])/np.maximum(a['C']+b['C'],.001)
value=np.clip(value,-.90,.65)
# Preserve fine crossings while damping isolated poor support.
C=gaussian_filter(conf,.35);F=gaussian_filter(value*conf,.35)/np.maximum(C,.001)
pred=F*C
# Explicit 512px source-bandwidth comparator, not a renderer screenshot.
# Both comparators use same two training dates; third date never fitted.
p512=np.asarray(Image.fromarray(pred.astype(np.float32)).resize((512,512),Image.Resampling.BILINEAR))
pback=np.asarray(Image.fromarray(p512).resize((N,N),Image.Resampling.BILINEAR))
support=(a['W']>0)&(b['W']>0)&(h['W']>0)&(h['C']>.18)
def metric(use):
 x=h['F'][use]
 return dict(count=int(use.sum()),zero_contrast_MAE=float(np.abs(x).mean()),resampled_512_training_contrast_MAE=float(np.abs(pback[use]-x).mean()),native_training_contrast_MAE=float(np.abs(pred[use]-x).mean()),native_corr=float(np.corrcoef(pred[use],x)[0,1]))
rep={'training_dates':dates[:2],'heldout_date':dates[2],'grid_size':[N,N],'native_source_bands_m':{'green':10,'nir':10,'scl':20},'scene_resample_spacing_m':float(2*meta['dem_window']*lod['step_m']/N),'eligible_pixels_all':metric(support),'strong_train_support':metric(support&(C>.35)),'strong_detail_support':metric(support&(C>.35)&(np.abs(F)>.10)),'train_conf_gt_035':int((C>.35).sum()),'encoding':'green reflectance log highpass (45m sigma), corroboration by NIR and two source dates; R=(logcontrast+.9)/1.55, G=confidence, B=0','limit':'Same-source temporally heldout contrast, not actual photographic render error, modern elevation, measured albedo or precise glacier material. Source incidence and subscene shadows may remain. Native 10m optical bands resampled to 10.124m scene grid, no finer source claimed.'}
raw=np.round(np.stack([np.clip((F+.90)/1.55,0,1),np.clip(C,0,1),np.zeros_like(C)],-1)*255).astype(np.uint8).tobytes()
p={'width':N,'height':N,'sha256':hashlib.sha256(raw).hexdigest(),'b64':base64.b64encode(raw).decode(),'source_center_dem_pixels':meta['dem_pixel_center'],'window_dem_pixels':meta['dem_window']}
(d/'west-native-contrast.json').write_text(json.dumps(p,separators=(',',':'))+'\n');(d/'west-native-contrast-report.json').write_text(json.dumps(rep,indent=2)+'\n');print(json.dumps(rep,indent=2))
# Independently dated source evidence; not a camera-facing background.
canvas=Image.new('RGB',(N*3,N+32),(18,23,29));draw=ImageDraw.Draw(canvas)
for k,(img,name) in enumerate([(pback,'512px training detail proxy'),(pred,'Near-native 800px training contrast'),(h['F']*h['C'],'Completely withheld Nov 17 source contrast')]):
 u=np.uint8(np.clip(.5+img*.65,0,1)*255);canvas.paste(Image.fromarray(u).convert('RGB'),(N*k,32));draw.text((N*k+8,5),name+' | modified Copernicus Sentinel data 2024',fill='white')
canvas.save(root/'proof/CP017-native-source-contrast-comparison.jpg',quality=89)
