#!/usr/bin/env python3
"""Spring source class proportions, common-grid context only. No actual
tent occupancy, access, surface mapping or present conditions."""
import json,hashlib
from pathlib import Path
import numpy as np
from osgeo import gdal
from scipy.ndimage import map_coordinates
p=Path(__file__).parent;rec=json.loads((p/'data/cp025-spring-acquisition.json').read_text());r=json.loads((p/'data/cp025-camp-report.json').read_text())
w,h=rec['grid_shape'];C0,R0,C1,R1=rec['grid_scene_bounds'];s=33.74669813433422;o=511;x0,z0,x1,z1=r['ground_bounds'];C= C0+(np.arange(w)+.5)*(C1-C0)/w;R=R0+(np.arange(h)+.5)*(R1-R0)/h;CC,RR=np.meshgrid(C,R);mask=((CC-o)*s>=x0)&((CC-o)*s<=x1)&((RR-o)*s>=z0)&((RR-o)*s<=z1)
arr=[];counts={}
for date in ['2024-04-26','2024-05-01','2025-04-21']:
 q=rec['dates'][date]['scl'];f=p/q['path'];assert hashlib.sha256(f.read_bytes()).hexdigest()==q['sha256'];a=gdal.Open(str(f)).ReadAsArray();arr.append(a);counts[date]={str(int(k)):int(n) for k,n in zip(*np.unique(a[mask],return_counts=True))}
a,b,t=arr;valid=np.isin(a,[5,11])&np.isin(b,[5,11])
snow=((a==11).astype(float)+(b==11).astype(float))*.5
n=512;X,Z=np.meshgrid(x0+(np.arange(n)+.5)*(x1-x0)/n,z0+(np.arange(n)+.5)*(z1-z0)/n)
u=(X/s+o-C0)*w/(C1-C0)-.5;v=(Z/s+o-R0)*h/(R1-R0)-.5
ss=map_coordinates(snow*valid,[v,u],order=1,mode='nearest');conf=map_coordinates(valid.astype(float),[v,u],order=1,mode='nearest');ss/=np.maximum(conf,.001)
old=np.fromfile(p/'shadow-raster.bin','u1').reshape(n*4,n,2);new=np.fromfile(p/'cp025-camp-shadow.bin','u1').reshape(n*5,n,2);assert np.array_equal(old,new[:4*n])
def atlas(a):
 q=np.ones((n*5,n,4),'u1')*255;q[:4*n,:,:2]=old;q[4*n:,:,:2]=a;q[4*n:,:,2]=np.round(ss*255).astype('u1');q[4*n:,:,3]=np.round(conf*255).astype('u1');return q
aa=atlas(new[4*n:]);bb=atlas(np.full((n,n,2),255,'u1'));aa.tofile(p/'cp025-camp-material-atlas.bin');bb.tofile(p/'cp025-base-material-atlas.bin')
report={'source_dates_training':['2024-04-26','2024-05-01'],'whole_independent_date':'2025-04-21','source_scene_cells':int(mask.sum()),'source_class_counts':counts,'training_snow_fraction':float(snow[mask&valid].mean()),'held_2025_snow_fraction':float((t[mask]==11).mean()),'source_class_native_m':20,'resampled_grid_local_m_approx':10.12,'detail_atlas_sha256':hashlib.sha256(aa.tobytes()).hexdigest(),'baseline_atlas_sha256':hashlib.sha256(bb.tobytes()).hexdigest(),'original_RGBA_first_two_channels_exact':bool(np.array_equal(aa[:4*n,:,:2],old)),'scope':'Two 2024 spring class dates define broad season material context; the entire later independent 2025 date is much snowier. No tent count/locations or actual current conditions inferred; photoreal visual hypothesis only.'}
(p/'data/cp025-spring-context-report.json').write_text(json.dumps(report,indent=2)+'\n');print(report)
