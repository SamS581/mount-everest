#!/usr/bin/env /usr/bin/python3
"""Inspect true 4m source spatial relief and resulting relative geometry changes.
Only source/fit consistency, never new accuracy, precise local features, or route."""
import json,hashlib
from pathlib import Path
import numpy as np
from osgeo import gdal
from scipy.ndimage import gaussian_filter,distance_transform_edt
from PIL import Image
p=Path(__file__).parent;d=p/'data';gdal.UseExceptions()
P=gdal.Open(str(d/'cp054-pleiades-2017-control-crop.tif')).ReadAsArray()
mask=np.asarray(Image.open(d/'cp054-qualified-native-mask.png'))>0
valid=(P>4000)&(P<9000)&np.isfinite(P);assert mask.sum()==230392
low=gaussian_filter(np.where(valid,P,0.),.8)/np.maximum(.001,gaussian_filter(valid.astype(np.float32),.8));interior=mask&(distance_transform_edt(mask)>2)
high=P-low
A=np.memmap(p/'cp047-turned-vb.bin',dtype='<f4',mode='r').reshape(-1,8);B=np.memmap(p/'cp054-pleiades-near-vb.bin',dtype='<f4',mode='r').reshape(-1,8)
delta=B[:len(A),1]-A[:,1];changed=delta!=0
F=np.memmap(p/'cp054-pleiades-near-idx.bin',dtype='<u4',mode='r').reshape(-1,3)
affected=np.r_[changed,np.ones(len(B)-len(A),bool)]
lengths=[]
for i in range(0,len(F),200000):
 t=F[i:i+200000];m=affected[t].all(1)
 xyz=B[t[m],:3];q=xyz[:,:,[0,2]]
 l=np.linalg.norm(q[:,[1,2,0]]-q[:,[0,1,2]],axis=2);lengths.append(l.max(1))
L=np.concatenate(lengths)
r=dict(scope='Native 4m source highpass vs its own smoothed component, mesh geometry deltas vs prior source/date; not independent survey accuracy or real route/conditions',native_qualified_cells=int(mask.sum()),native_interior_cells=int(interior.sum()),native_abs_minus_sigma3_2m_smoothed_quantiles_m=np.percentile(abs(high[interior]),[50,90,95,99]).tolist(),native_highpass_median_m=float(np.median(high[interior])),actual_original_height_changed_vertices=int(changed.sum()),actual_abs_original_height_delta_quantiles_m=np.percentile(abs(delta[changed]),[50,90,95,99,100]).tolist(),actual_signed_height_delta_quantiles_m=np.percentile(delta[changed],[1,10,50,90,99]).tolist(),all_affected_faces_count=len(L),max_edge_horizontal_quantiles_m=np.percentile(L,[10,50,90,99,100]).tolist(),native_source_posting_m=4)
(d/'cp054-native-detail-audit.json').write_text(json.dumps(r,indent=2));print(json.dumps(r,indent=2))
