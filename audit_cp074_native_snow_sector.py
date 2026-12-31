#!/usr/bin/env python3
"""Prospective distinct fictional scene on already independently qualified terrain.
No actual access/path, real ascent, safety, or current surface conditions."""
from pathlib import Path
import json
import numpy as np
from scipy.ndimage import gaussian_filter,map_coordinates
p=Path(__file__).parent
s=(p/'audit_cp068_virtual_ray_support.py').read_text()
s=s[:s.index('views=[eval_view(')]
s=s.replace('L,num=label(bare,np.ones((3,3),np.uint8))','L,num=label(snow,np.ones((3,3),np.uint8))').replace('assert counts[k]==2902','assert counts[k]==28575')
old='r,c=np.unravel_index(int(np.argmax(inner)),inner.shape)'
new='''
valid=(H>4000)&(H<9000);h=np.where(valid,H,0.)
gy,gx=np.gradient(h,4.);slope=np.rad2deg(np.arctan(np.hypot(gx,gy)))
smooth=gaussian_filter(h,4)/np.maximum(gaussian_filter(valid.astype(float),4),1e-6)
curvature=np.abs(h-smooth)
local=gaussian_filter(curvature*valid,4)/np.maximum(gaussian_filter(valid.astype(float),4),1e-6)
eligible=core&(inner*4>=65.)&(slope<=35.)
assert eligible.sum()>=1000
score=np.where(eligible,local,-1.)
r,c=np.unravel_index(int(np.argmax(score)),inner.shape)
'''
assert old in s;s=s.replace(old,new).replace('W,Hpix=80,45','W,Hpix=120,68')
s=s.replace("stats['coverage_quality_score']=",'''near_snow=(snowpix&near)
 stats['near_snow_frame_fraction']=float(near_snow.mean())
 stats['near_source_height_relief_m']=float(np.percentile(hval[good&near],95)-np.percentile(hval[good&near],5)) if (good&near).any() else 0.
 stats['coverage_quality_score']=''')
s=s.replace("stats['qualified']=bool(stats['near_bare_frame_fraction']>=.10 and stats['valid_native_frame_fraction']>=.30 and stats['mid_native_frame_fraction']>=.05 and rel>=8)","stats['qualified']=bool(stats['near_snow_frame_fraction']>=.25 and stats['valid_native_frame_fraction']>=.65 and stats['mid_native_frame_fraction']>=.20 and stats['near_source_height_relief_m']>=3.)")
exec(compile(s,'<CP074 prospective source-only virtual sector>', 'exec'),globals())
views=[eval_view(a) for a in range(0,360,45)]
rank=sorted(views,key=lambda x:(not x['qualified'],-x['mid_native_frame_fraction'],x['heading_index']));best=rank[0]
paired=[eval_view(best['heading_index']*45,x) for x in [0.,2.,-2.]]
result=dict(scope='Distinct fictional local measured source region, source-grid approximation only; exact 4m March2017 terrain independently aligned to earlier 8m, separate persistent SCL autumn2024 snow, no actual current condition or real access/routes. No actual native render or geometry changes.',selection='Largest persistent snow component, native source margin ≥65m, model slope criterion ≤35 degrees, maximize local mean abs source height minus Gaussian 16m scale and row-major tie. Predeclared heading among qualified by max mid native coverage; exact fixed and ±2m fictional comparisons.',component_cells=int(counts[k]),eligible_model_cells=int(eligible.sum()),local_source_relief_score_m=float(local[r,c]),qualification='Each of three: ≥65% source-native, ≥25% near source snow, ≥20% mid native, ≥3m near visible native height relief',headings=views,selected_heading_index=best['heading_index'],fixed_translated=paired,gate=bool(all(x['qualified'] for x in paired)))
(d/'cp074-native-snow-sector.json').write_text(json.dumps(result,indent=2))
print(json.dumps({k:v for k,v in result.items() if k!='headings'},indent=2))
