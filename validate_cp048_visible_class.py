#!/usr/bin/env /usr/bin/python3
"""Compare actual shader snow fractions to dated contextual source labels.
Actual class projection, not photographic accuracy/current snow."""
from pathlib import Path
import json,hashlib,numpy as np,base64
from PIL import Image
from osgeo import gdal
from scipy.ndimage import map_coordinates
p=Path(__file__).parent;d=p/'data';meta=json.load(open(d/'cp017-native-acquisition.json'));dates=['2024-10-28','2024-11-07','2024-11-17'];A=[]
for dt in dates:
 f=d/'satellite-cache'/f'cp017-native-{dt}-scl.tif';assert hashlib.sha256(f.read_bytes()).hexdigest()==meta['dates'][dt]['bands']['scl']['sha256'];D=gdal.Open(str(f));A.append(D.ReadAsArray());g=D.GetGeoTransform()
atlas=np.asarray(Image.open(d/'cp048-corroborated-surface-mask.png'),float)/255
B=json.load(open(d/'satellite-acquisition.json'))['grid']['bounds'];L=json.load(open(d/'lod-report.json'));s=L['step_m'];o=L['origin_px'];m=(B[2]-B[0])/1024;G=json.load(open(d/'glacier-context-material.json'));GC=np.frombuffer(base64.b64decode(G['b64']),np.uint8).reshape(512,512,3).astype(float)/255;Q=json.load(open(d/'cp045-harmonic-eye-report.json'))['views']
def decode(f):
 U=np.asarray(Image.open(f),dtype=np.uint32);n=(U[:,:,0]<<16)|(U[:,:,1]<<8)|U[:,:,2];return n.astype(float)/16-200000,n>0
def metrics(pred,labels,M):
 y=labels[M]==11;v=pred[M];return {'count':int(M.sum()),'binary_agreement':float(np.mean((v>.5)==y)) if M.any() else None,'class_fraction_absolute_error':float(np.mean(abs(v-y))) if M.any() else None}
actual=[]
for i in range(1,5):
 tag='world' if i<4 else 'candidate-world';v=i if i<4 else 1
 x,M=decode(p/f'egl-cp047-{tag}-x-view-{v}.png');y,_=decode(p/f'egl-cp047-{tag}-y-view-{v}.png');z,_=decode(p/f'egl-cp047-{tag}-z-view-{v}.png')
 E=B[0]+(x/s+o+.5)*m;N=B[3]-(z/s+o+.5)*m;u=(E-g[0])/g[1]-.5;r=(N-g[3])/g[5]-.5
 C=np.stack([map_coordinates(t.astype(float),[r,u],order=0,mode='constant',cval=0) for t in A]);C0=map_coordinates(atlas[:,:,1],[r,u],order=1,mode='constant',cval=0)
 debris=map_coordinates(GC[:,:,1],[((z/s+o-530)/240+.5)*512-.5,((x/s+o-340)/240+.5)*512-.5],order=1,mode='constant',cval=0)
 dis=np.sqrt((x-Q[i-1]['x'])**2+(y-Q[i-1]['eye'])**2+(z-Q[i-1]['z'])**2)
 sel=M&(dis>380)&(dis<5000)&(debris<.2)&(C0>.8)&np.isin(C[0],[5,11])&(C[0]==C[1]);held=sel&np.isin(C[2],[5,11])
 a=np.asarray(Image.open(p/f'egl-cp048-snow-base-view-{i}.png'),float)[:,:,0]/255;b=np.asarray(Image.open(p/f'egl-cp048-snow-candidate-view-{i}.png'),float)[:,:,0]/255
 actual.append({'view':i,'held_eligible':int(held.sum()),'train_class_agreement_old':metrics(a,C[0],sel),'train_class_agreement_new':metrics(b,C[0],sel),'held_class_old':metrics(a,C[2],held),'held_class_new':metrics(b,C[2],held),'held_bare_old':metrics(a,C[2],held&(C[2]==5)),'held_bare_new':metrics(b,C[2],held&(C[2]==5)),'held_snow_old':metrics(a,C[2],held&(C[2]==11)),'held_snow_new':metrics(b,C[2],held&(C[2]==11))})
r={'scope':'Actual depth-tested snow material blend (quantized grayscale), contextual 2024 held date class agreement only; not measured actual snow fraction or photographic accuracy, not same-date terrain conditions.','actual_views':actual}
(d/'cp048-visible-class-validation.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps({'actual_views':[dict(view=v['view'],held_eligible=v['held_eligible'],old=v['held_class_old'],new=v['held_class_new']) for v in actual]},indent=2))
