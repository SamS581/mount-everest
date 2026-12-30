#!/usr/bin/env /usr/bin/python3
"""Local independent relative source registration; frozen 128m proxy blocks.
March2017 4m and 2002–16 8m comparison, not absolute survey/geoid conversion,
current conditions or true geological stability."""
from pathlib import Path
import hashlib,json
import numpy as np
from osgeo import gdal
from scipy.ndimage import map_coordinates,distance_transform_edt,gaussian_filter
from PIL import Image,ImageDraw
p=Path(__file__).parent;d=p/'data';gdal.UseExceptions()
a=json.load(open(d/'cp054-pleiades-crop-acquisition.json'));f=d/'cp054-pleiades-2017-control-crop.tif';assert hashlib.sha256(f.read_bytes()).hexdigest()==a['crop_sha256']
pd=gdal.Open(str(f));P=pd.ReadAsArray();pg=pd.GetGeoTransform();valid=np.isfinite(P)&(P>4000)&(P<9000)
z=np.load(d/'cp054-expanded-preflight-8m.npz');H=z['D'];E=z['E'];N=z['N'];hv=np.isfinite(H)&(z['err']>0)&(z['err']<=100);train0=z['train'];held0=z['held']
q0=(N-pg[3])/pg[5]-.5;p0=(E-pg[0])/pg[1]-.5
srcdist=distance_transform_edt(np.pad(valid,1))[1:-1,1:-1]*4
floor=map_coordinates(srcdist,[q0,p0],order=1,mode='constant',cval=0)>45
train=train0&floor;held=held0&floor
blocks=lambda m:len(np.unique(np.stack([(E[m]//128).astype(int),(N[m]//128).astype(int)],1),axis=0))
M=valid.astype(np.float32);Ps=gaussian_filter(np.where(valid,P,0.),.8)/np.maximum(.001,gaussian_filter(M,.8))
def residual(mask,dx,dy):
 pp=map_coordinates(Ps,[q0[mask]-dy/4,p0[mask]+dx/4],order=1,mode='constant',cval=np.nan);return pp-H[mask]
def stat(q):
 q=q[np.isfinite(q)]
 return dict(count=len(q),median_m=float(np.median(q)),MAE_m=float(np.abs(q).mean()),NMAD_m=float(1.4826*np.median(abs(q-np.median(q)))),p95_abs_m=float(np.quantile(abs(q),.95)),p99_abs_m=float(np.quantile(abs(q),.99))) if len(q) else {'count':0}
rep=dict(scope='Relative independent old HMA 8m native scene to 2017 4m source on preregistered separately dated stable-bare proxy blocks; not survey truth/geoid conversion or current conditions',train_count=int(train.sum()),held_count=int(held.sum()),train_blocks=blocks(train),held_blocks=blocks(held),source_valid=int(valid.sum()),source_total=int(valid.size))
passed=train.sum()>500 and held.sum()>100 and blocks(train)>=5 and blocks(held)>=3
if not passed:
 rep['selected_for_source_geometry_test']=False;rep['reason']='After actual 4m valid/edge support, preregistered independent sample/block gate failed.'
else:
 grid=[]
 for dx in range(-16,17,4):
  for dy in range(-16,17,4):
   vals=residual(train,dx,dy);med=float(np.median(vals));grid.append((float(abs(vals-med).mean()),dx,dy,med))
 grid.sort();_,Xoff,Yoff,med=grid[0]
 zero=residual(train,0,0);zeroMed=float(np.median(zero));hold=residual(held,Xoff,Yoff);hz=residual(held,0,0)
 if abs(hold-med).mean()>=abs(hz-zeroMed).mean()*.99:Xoff=Yoff=0;med=zeroMed;hold=hz
 pp=map_coordinates(Ps,[q0-Yoff/4,p0+Xoff/4],order=1,mode='constant',cval=np.nan);res=pp-H-med;full=floor&hv
 B=json.load(open(d/'cp054-visible-crop-audit.json'))['selected']['bounds'];scene=full&(E>B[0])&(E<B[2])&(N>B[1])&(N<B[3])
 rep.update(fitted_horizontal_source_sampling_shift_m=[Xoff,Yoff],fitted_vertical_P_minus_NepalDTM_m=med,cp032_scene_offset_m=7.658203125,training_stable=stat(residual(train,Xoff,Yoff)-med),held_stable_aligned=stat(hold-med),held_stable_unaligned=stat(hz),held_vertical_only=stat(hz-zeroMed),full_independent_native_8m_overlap=stat(res[full]),scene_independent_native_8m_overlap=stat(res[scene]),scene_within_18m_fraction=float((abs(res[scene])<18).mean()),source_native_posting_m=4,source_dates='2017-03-23 Pléiades; 2002–2016 adjusted HMA stereo; 2024 optical bare proxy')
 # Same held registration criterion previously used for selected CP034 plus
 # strong cross-source support within predeclared actual scene box. CP034
 # builder required held MAE<2m. No tuning to held residuals or source epoch.
 rep['selected_for_source_geometry_test']=bool(rep['held_stable_aligned']['MAE_m']<2. and rep['scene_within_18m_fraction']>.75)
 # Keep source independent QA map for audit; no rendering if failed.
 if rep['selected_for_source_geometry_test']:
  np.savez_compressed(d/'cp054-relative-registration.npz',residual=res.astype(np.float32),qualified=scene&(abs(res)<18.),full=full,train=train,held=held)
(d/'cp054-source-alignment-report.json').write_text(json.dumps(rep,indent=2));print(json.dumps(rep,indent=2))
# Native source hillshade is source-derived illustration, not photo.
dy,dx=np.gradient(np.where(valid,P,0.),4);norm=np.stack([-dx,np.ones_like(P),dy],-1);norm/=np.maximum(1,np.linalg.norm(norm,axis=-1,keepdims=True));shade=np.uint8(np.clip(.17+.83*np.maximum(norm@np.array([.3,.8,.52]),0),0,1)*255);shade[~valid]=0
im=Image.new('RGB',(P.shape[1],P.shape[0]+30),(18,22,27));dr=ImageDraw.Draw(im);im.paste(Image.fromarray(shade).convert('RGB'),(0,30));dr.text((8,8),'Actual native 4m DEM hillshade | March 2017 | not photograph',fill='white')
im.save(p/'proof/CP054-native-4m-source-hillshade.jpg',quality=94)
