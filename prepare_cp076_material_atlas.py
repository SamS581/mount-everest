#!/usr/bin/env python3
"""Existing CP037 measured coarse geometry and conservative separately dated snow mask."""
from pathlib import Path
import numpy as np,json,hashlib,base64
from PIL import Image
from scipy.ndimage import map_coordinates,distance_transform_edt,gaussian_filter
from osgeo import gdal
from pyproj import Transformer
p=Path('.');d=p/'data'
s=(p/'prepare_cp036_scenic_vista.py').read_text()
exec(compile(s[s.index('from pathlib import Path'):s.index('# deterministic grid')],'<CP034 verified source support>', 'exec'),globals())
acq=json.load(open(d/'cp076-scl-acquisition.json'));arrays=[]
for v in acq['crops']:
 f=p/v['path'];assert hashlib.sha256(f.read_bytes()).hexdigest()==v['sha256']
 ds=gdal.Open(str(f));arrays.append(ds.ReadAsArray());cg=ds.GetGeoTransform()
snow=np.logical_and.reduce([a==11 for a in arrays]);assert int(snow.sum())==acq['three_date_snow_cells']
# Grade only where full source class cell and ≥20m same-class margin;
# the 4m projected lookup is a conservative mask, not 4m class accuracy.
sd=distance_transform_edt(np.pad(snow,1))[1:-1,1:-1]*20
core=snow&(sd>=20)
scene=json.load(open(d/'cp037-snow-skin-report.json'))['views'][0];px,pz=scene['x'],scene['z']
lod=json.load(open(d/'lod-report.json'));st=lod['step_m'];o=lod['origin_px'];bounds=json.load(open(d/'satellite-acquisition.json'))['grid']['bounds'];merc=(bounds[2]-bounds[0])/1024
tf=Transformer.from_crs(3857,32645,always_xy=True)
origin=np.floor(np.array([px-86,pz-86])/4)*4;n=44
x,z=np.meshgrid(origin[0]+(np.arange(n)+.5)*4,origin[1]+(np.arange(n)+.5)*4)
qual=np.ones((n,n),bool)
for dx,dz in [(0,0),(-2,-2),(2,-2),(-2,2),(2,2)]:
 xx=x+dx;zz=z+dz;c=xx/st+o;r=zz/st+o
 X=bounds[0]+(c+.5)*merc;Y=bounds[3]-(r+.5)*merc
 ee,nn=tf.transform(X,Y)
 u=(ee+Xoff-gt[0])/4-.5;v=(nn+Yoff-gt[3])/-4-.5
 native=map_coordinates(valid.astype(np.float32),[v,u],order=1,mode='constant',cval=0)>.99999
 near=map_coordinates(dist,[v,u],order=1,mode='constant',cval=0)>=18
 cu=(ee-cg[0])/20-.5;cv=(cg[3]-nn)/20-.5
 cl=map_coordinates(core.astype(np.uint8),[cv,cu],order=0,mode='constant',cval=0)>0
 qual&=native&near&cl
rad=np.hypot(x-px,z-pz)<=83
q=qual&rad
A=np.zeros((n,n,3),np.uint8);A[:,:,0]=q*255
f=d/'cp076-source-snow-mask.png';Image.fromarray(A).save(f)
# Exact source map unpack; 1K RGB diffuse and native normal/ARM, small high-pass
# tangent-normal residual from genuine source maps to avoid double-counting
# centimeter polygon snow relief already in CP037 mesh. No new displacement.
mat=json.load(open(d/'cp076-snow02-acquisition.json'))
for e in mat['maps']:
 f=p/e['path'];assert hashlib.sha256(f.read_bytes()).hexdigest()==e['sha256']
a=np.array(Image.open(d/'cp076-snow02/Diffuse.jpg').convert('RGB'))/255.
lin=np.where(a<=.04045,a/12.92,((a+.055)/1.055)**2.4);mean=lin.mean((0,1))
norm=np.array(Image.open(d/'cp076-snow02/nor_gl.jpg').convert('RGB'),dtype=np.float32)/255.
g=(norm[:,:,:2]*2.-1.)/np.maximum(norm[:,:,2:],.25)
# Remove actual low-frequency scan gradient which is already represented by
# CP037 physical geometry; retain fine normal residual <=0.5 slope.
g-=gaussian_filter(g,(8,8,0),mode='wrap')
peak=float(np.max(np.abs(g)));g=np.clip(g,-.5,.5)
pack=np.zeros((1024,1024,3),np.uint8);pack[:,:,:2]=np.rint((g+.5)*255).astype(np.uint8);pack[:,:,2]=255
nf=d/'cp076-snow02-normal-residual.png';Image.fromarray(pack).save(nf)
arm=np.array(Image.open(d/'cp076-snow02/arm.jpg').convert('RGB'))/255.
report=dict(scope='Existing CP037 exact 2017 coarse source and 3 autumn2024 source class only, generic CC0 snow surface. 4m atlas all five checks conservatively require native and true class source, not local measured material or current snow. No geometry/real access.',world_origin_m=origin.tolist(),cell_m=4,width=n,height=n,centre_model_m=[px,pz],native_snow_qualified_cells=int(q.sum()),scope_cells=int(rad.sum()),scope_fraction=float(q.sum()/rad.sum()),source_mask_sha256=hashlib.sha256((d/'cp076-source-snow-mask.png').read_bytes()).hexdigest(),source_mean_linear_RGB=mean.tolist(),source_ao_mean=float(arm[:,:,0].mean()),source_roughness_mean=float(arm[:,:,1].mean()),normal_residual_unclipped_peak=peak,normal_residual_sha256=hashlib.sha256(nf.read_bytes()).hexdigest(),source_phys_width_m=2,gate=bool(q.sum()/rad.sum()>=.90))
(d/'cp076-material-atlas.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
