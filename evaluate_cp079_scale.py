#!/usr/bin/env python3
"""Frozen source map consistency only. Generic analog, not measured site height."""
from pathlib import Path
import json,hashlib,numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter,map_coordinates
from scipy.interpolate import RegularGridInterpolator
p=Path('data/cp079-scan');a=json.load(open(p/'acquisition.json'))
for f in a['files']:assert hashlib.sha256(Path(f['file']).read_bytes()).hexdigest()==f['sha256']
d=np.array(Image.open(p/'rocky_terrain_03_disp_1k.png'));N=np.asarray(Image.open(p/'rocky_terrain_03_nor_gl_1k.jpg').convert('RGB'),float)/127.5-1
assert d.shape==(1024,1024) and N.shape==(1024,1024,3)
assert d.max()>255
d=d.astype(np.float64)/65535;normal_z=N[:,:,2];m=normal_z>=.5
mask=gaussian_filter(m.astype(float),2)
target=gaussian_filter(np.where(m[:,:,None],np.stack([-N[:,:,0]/np.maximum(normal_z,.5),N[:,:,1]/np.maximum(normal_z,.5)],axis=2),0),(2,2,0))/np.maximum(mask[:,:,None],1e-8)
g=np.gradient(gaussian_filter(d,2),90/1024);X=np.stack([g[1],g[0]],axis=2)
row,col=np.indices(d.shape);valid=(mask>.999)&(row>=8)&(row<1016)&(col>=8)&(col<1016)
block_r=row//128;block_c=col//128;hold=(block_r+2*block_c)%4==0;train=valid&~hold;test=valid&hold
A=float((X[train]*target[train]).sum()/(X[train]**2).sum());assert np.isfinite(A)
pred=A*X
rmse=lambda z:float(np.sqrt(np.mean(z*z)))
before=rmse(target[test]);after=rmse((target-pred)[test]);corr=float(np.mean(np.sum(pred[test]*target[test],axis=1))/np.sqrt(np.mean(np.sum(pred[test]**2,axis=1))*np.mean(np.sum(target[test]**2,axis=1))))
blocks=[]
for i in range(8):
 for j in range(8):
  if (i+2*j)%4:continue
  k=valid&(block_r==i)&(block_c==j)
  if not k.any():continue
  v=float((X[k]*target[k]).sum()/(X[k]**2).sum())
  blocks.append(dict(row=i,col=j,count=int(k.sum()),scale=v,rmse_before=rmse(target[k]),rmse_after=rmse((target-pred)[k])))
frac=float(np.mean([v['rmse_after']<v['rmse_before'] for v in blocks]));med=float(np.median([v['scale'] for v in blocks]))
# One-to-one 90m analog residual, no arbitrary scale changes. Capture
# exact source anchor coordinates, include final fractional edge.
coords=np.arange(1024)*90/1024+.5*90/1024
anchors=np.r_[coords[0],np.arange(4.,90.,4.),coords[-1]]
rr,cc=np.meshgrid(anchors,anchors,indexing='ij')
pixels=np.stack([(rr-.5*90/1024)/(90/1024),(cc-.5*90/1024)/(90/1024)])
coarse=map_coordinates(d,pixels,order=1,mode='nearest')
interp=RegularGridInterpolator((anchors,anchors),coarse,method='linear',bounds_error=True)
y,x=np.meshgrid(coords,coords,indexing='ij');low=interp((y,x));res=A*(d-low);p99=float(np.percentile(abs(res),99));mx=float(abs(res).max())
gate=bool(A>0 and after<=.8*before and corr>=.60 and frac>=.75 and med>0 and abs(med/A-1)<=.20 and p99<=.65 and mx<=1.50)
r=dict(scope='Source-only disjoint spatial map consistency, no site height or real surface claim.',positive_training_scale_m_per_unit=A,held_valid=int(test.sum()),training_valid=int(train.sum()),held_rmse_zero=before,held_rmse_physical=after,held_improvement_fraction=1-after/before,held_vector_correlation=corr,held_blocks=len(blocks),held_fraction_improved=frac,held_median_independent_scale=med,held_median_relative_difference=abs(med/A-1),zero_anchor_residual_abs_p99_m=p99,zero_anchor_residual_abs_max_m=mx,gate=gate,held=blocks)
(p/'gradient-scale-report.json').write_text(json.dumps(r,indent=2));print(json.dumps({k:v for k,v in r.items() if k!='held'},indent=2))
