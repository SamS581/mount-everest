#!/usr/bin/env python3
"""Two-date native optical class predictor; preserve regional snow mean.
SCL is a 20m source category (NOT subpixel snow truth); native green/NIR 10m."""
import base64,hashlib,json
from pathlib import Path
import numpy as np
from scipy.ndimage import gaussian_filter, binary_dilation, binary_erosion, map_coordinates
from scipy.optimize import minimize
from scipy.special import expit
from osgeo import gdal
from PIL import Image,ImageDraw
r=Path(__file__).parent;d=r/'data';meta=json.loads((d/'cp017-native-acquisition.json').read_text());N=meta['size'];assert N==800
dates=['2024-10-28','2024-11-07','2024-11-17']
def read(date,b):
 p=d/'satellite-cache'/f'cp017-native-{date}-{b}.tif';assert hashlib.sha256(p.read_bytes()).hexdigest()==meta['dates'][date]['bands'][b]['sha256']
 a=gdal.Open(str(p)).ReadAsArray();assert a.shape==(N,N)
 return a if b=='scl' else a.astype(np.float32)*.0001-.1
def fields(date):
 g=read(date,'green');n=read(date,'nir');s=read(date,'scl')
 valid=np.isin(s,[5,11])&(g>.05)&(n>.035)&(g<1.5)&(n<1.5)
 l=np.log(np.maximum(g,.025));q=np.log(np.maximum(n,.025));w=valid.astype(float)
 avg=gaussian_filter(l*w,4.5)/np.maximum(gaussian_filter(w,4.5),.001)
 X=np.stack([l,q,l-q,l-avg,(l-q)**2,l*q],-1);return X,valid,s==11
D=[fields(x) for x in dates];rng=np.random.default_rng(261);xs=[];ys=[]
for X,v,y in D[:2]:
 for k in [False,True]:
  i=np.flatnonzero(v&(y==k));i=rng.choice(i,min(20000,len(i)),replace=False);xs.append(X.reshape(-1,6)[i]);ys.append(np.full(len(i),k,float))
X=np.concatenate(xs);y=np.concatenate(ys);mean=X.mean(0);std=X.std(0);X=(X-mean)/std;X=np.column_stack([X,np.ones(len(X))])
def fun(w):
 z=X@w;return (np.logaddexp(0,z)-y*z).mean()+.003*np.dot(w[:-1],w[:-1]), X.T@(expit(z)-y)/len(y)+np.r_[.006*w[:-1],0]
res=minimize(fun,np.zeros(X.shape[1]),jac=True,method='L-BFGS-B');assert res.success
Q=[expit(((x-mean)/std)@res.x[:-1]+res.x[-1]) for x,v,y in D]
# Two-date support and agreement; do not optimize to held date.
v0,v1=D[0][1],D[1][1];w=(v0&v1).astype(float)*np.exp(-abs(Q[0]-Q[1])/.30);p=(Q[0]+Q[1])*.5
# Regional baseline and optical observation support use identical geo bounds.
old=json.loads((d/'west-spectral-material.json').read_text())['mask'];old=np.frombuffer(base64.b64decode(old['b64']),np.uint8).reshape(512,512,3)/255.
old=np.stack([np.asarray(Image.fromarray(old[:,:,i].astype(np.float32)).resize((N,N),Image.Resampling.BILINEAR)) for i in range(3)],-1)
base=old[:,:,0]
# Zero-mean fine detail (source grid ~10m, 45m band), suppress unsupported.
smooth=gaussian_filter(p*w,4.5)/np.maximum(gaussian_filter(w,4.5),.001)
detail=(p-smooth)*w
# Remove mean of residual in source footprint; bounded contrast. Low-frequency
# rule is deliberately not learned from or adjusted using the held date.
detail-=gaussian_filter(detail,4.5)
detail*=w
cand=np.clip(base+detail*.92,0,1)
hold=D[2];eligible=hold[1]&(old[:,:,1]>.75)&(w>.3)
edge=binary_dilation(hold[2],iterations=2)&~binary_erosion(hold[2],iterations=2)
def score(sel):
 a,b=base[sel],cand[sel];t=hold[2][sel].astype(float)
 return dict(count=int(sel.sum()),baseline_Brier=float(((a-t)**2).mean()),candidate_Brier=float(((b-t)**2).mean()),baseline_agreement=float(((a>.5)==(t>.5)).mean()),candidate_agreement=float(((b>.5)==(t>.5)).mean()))
rep={'training_dates':dates[:2],'heldout_date':dates[2],'native_green_nir_m':10,'native_scl_m':20,'class_training_rows':int(len(y)),'score_all':score(eligible),'score_boundary':score(eligible&edge),'score_held_rock':score(eligible&~hold[2]),'score_held_snow':score(eligible&hold[2]),'supported_cells':int((w>.3).sum()),'mean_abs_fraction_change':float(abs(cand-base).mean()),'mean_fraction_change':float((cand-base).mean()),'coarse_45m_MAE':float(abs(gaussian_filter(cand-base,4.5)).mean()),'fit_coefficients':res.x.tolist(),'feature_center':mean.tolist(),'feature_std':std.tolist(),'scope':'Temporally withheld source SCL comparison, not calibrated reflectance, true subpixel snow or actual camera-image error. Native 10m optical and 20m SCL; no new measured geometry.'}
print(json.dumps(rep,indent=2));(d/'cp026-native-separation-report.json').write_text(json.dumps(rep,indent=2)+'\n')
# Reuse unused B channel of native CP017 (RG previous exact), storing
# signed perturbation around zero. B=128 yields no correction.
a=json.loads((d/'west-native-contrast.json').read_text());raw=np.frombuffer(base64.b64decode(a['b64']),np.uint8).reshape(N,N,3).copy()
assert np.all(raw[:,:,2]==0);raw[:,:,2]=np.clip(np.rint(128+(cand-base)*255),0,255).astype(np.uint8)
b=raw.tobytes();a.update(sha256=hashlib.sha256(b).hexdigest(),b64=base64.b64encode(b).decode('ascii'))
(d/'cp026-native-separation.json').write_text(json.dumps(a,separators=(',',':'))+'\n')
canvas=Image.new('RGB',(1200,432),'white');di=ImageDraw.Draw(canvas)
for i,(im,name) in enumerate([(base,'CP014/17 baseline regional fraction'),(cand,'Native optical signed detail candidate'),(hold[2].astype(float),'Whole held 20m SCL snow category')]):
 canvas.paste(Image.fromarray(np.uint8(im*255)).resize((400,400)),(i*400,32));di.text((i*400+5,5),name,fill='black');di.text((i*400+5,18),'Modified Copernicus Sentinel data 2024',fill='black')
canvas.save(r/'proof/CP026-native-separation-source.jpg',quality=91)
