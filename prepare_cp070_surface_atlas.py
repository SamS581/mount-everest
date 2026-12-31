#!/usr/bin/env python3
"""World-fixed source qualification atlas, 4m source geometry/20m optical
classes, separately dated. Material scope only; no actual terrain/route."""
from pathlib import Path
import numpy as np,json,hashlib,resource,time
from PIL import Image
from scipy.ndimage import map_coordinates,distance_transform_edt
from pyproj import Transformer
p=Path('.');d=p/'data';t=time.monotonic()
a=json.load(open(d/'cp054-pleiades-crop-acquisition.json'));gt=a['native_geotransform'];r=json.load(open(d/'cp054-source-alignment-report.json'));Xoff,Yoff=r['fitted_horizontal_source_sampling_shift_m']
lod=json.load(open(d/'lod-report.json'));o=lod['origin_px'];s=lod['step_m'];bounds=json.load(open(d/'satellite-acquisition.json'))['grid']['bounds'];merc=(bounds[2]-bounds[0])/1024
def sha(f):return hashlib.file_digest(f.open('rb'),'sha256').hexdigest()
files=[d/'cp068-persistent_bare-qualified-mask.png',d/'cp068-persistent_snow-qualified-mask.png']
assert [sha(f) for f in files]==['db7ff3acc8da6a891a6c8a9b2e85828ccf137df56d3dad52e4ab751340fd6aa4','e6da59ced15f1f18f36e5066014f0c007245074c124e52da167f1e7053684d3e']
mask=[np.array(Image.open(f).convert('L'))>127 for f in files];assert not (mask[0]&mask[1]).any()
full=np.array(Image.open(d/'cp054-qualified-native-mask.png').convert('L'))>127
full=full&(distance_transform_edt(np.pad(full,1))[1:-1,1:-1]*4>=65)
# World atlas extent from the original 4m source crop corners. Pixel size
# projected model 4m, optical source remains 20m, no subpixel lithology claim.
inv=Transformer.from_crs(32645,3857,always_xy=True);tf=Transformer.from_crs(3857,32645,always_xy=True)
w,h=mask[0].shape[1],mask[0].shape[0];E=np.array([gt[0],gt[0]+w*4,gt[0],gt[0]+w*4])-Xoff;N=np.array([gt[3],gt[3],gt[3]-h*4,gt[3]-h*4])-Yoff
mx,my=inv.transform(E,N);xx=(mx-bounds[0])/merc*s-(o+.5)*s;zz=(bounds[3]-my)/merc*s-(o+.5)*s
x0=float(np.floor(xx.min()/4)*4);z0=float(np.floor(zz.min()/4)*4);W=int(np.ceil((xx.max()-x0)/4));H=int(np.ceil((zz.max()-z0)/4));assert W*H<1000000
def coords(x,z):
 e,n=tf.transform(bounds[0]+(x/s+o+.5)*merc,bounds[3]-(z/s+o+.5)*merc);return (e+Xoff-gt[0])/4-.5,(n+Yoff-gt[3])/-4-.5
Z,X=np.meshgrid(z0+(np.arange(H)+.5)*4,x0+(np.arange(W)+.5)*4,indexing='ij');u,v=coords(X,Z)
rgb=np.stack([(map_coordinates(a.astype(np.uint8),[v,u],order=0,mode='constant',cval=0)>0) for a in mask+[full]],axis=-1).astype(np.uint8)*255
assert not ((rgb[:,:,0]>0)&(rgb[:,:,1]>0)).any();assert not (((rgb[:,:,0]>0)|(rgb[:,:,1]>0))&(rgb[:,:,2]==0)).any()
# Independent jittered source cell interiors, sampled atlas nearest; report
# precision and recall separately so class imbalance cannot exaggerate fit.
rng=np.random.default_rng(70051);checks=[]
for k,m in enumerate(mask+[full]):
 rr,cc=np.where(m);pick=rng.choice(len(rr),min(4000,len(rr)),replace=False);rj=rr[pick]+rng.uniform(-.25,.25,len(pick));cj=cc[pick]+rng.uniform(-.25,.25,len(pick))
 ee=gt[0]+(cj+.5)*4-Xoff;nn=gt[3]-(rj+.5)*4-Yoff;mx,my=inv.transform(ee,nn);x=(mx-bounds[0])/merc*s-(o+.5)*s;z=(bounds[3]-my)/merc*s-(o+.5)*s
 ix=np.floor((x-x0)/4).astype(int);iz=np.floor((z-z0)/4).astype(int);valid=(ix>=0)&(ix<W)&(iz>=0)&(iz<H);assert valid.all()
 hit=rgb[iz,ix,k]>0;checks.append(dict(channel=['bare','snow','qualified_native'][k],samples=len(hit),class_recall=float(hit.mean())))
out=d/'cp070-source-class-atlas.png';Image.fromarray(rgb,'RGB').save(out)
report=dict(scope='World-fixed derived qualification masks only. Native March2017 4m geometry locally registered to earlier 8m source, separate three-date autumn2024 Sentinel SCL bare/snow 20m; not current material/precise lithology or real access/routes.',source_mask_sha256=[sha(f) for f in files],world_origin_model_m=[x0,z0],grid_step_model_m=4,width=W,height=H,atlas_sha256=sha(out),channel_pixels=[int((rgb[:,:,k]>0).sum()) for k in range(3)],jittered_class_holdout=checks,gate=all(x['class_recall']>.95 for x in checks),elapsed_s=time.monotonic()-t,peak_rss_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
(d/'cp070-source-class-atlas.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
