#!/usr/bin/env python3
"""Approximate source-only angle support viability. No actual local material inference."""
from pathlib import Path
import numpy as np,json
p=Path('.');d=p/'data'
s=(p/'audit_cp072_snow_landform.py').read_text();s=s[:s.index('rows=[]')]
exec(compile(s,'<CP073 existing frozen source ray geometry>','exec'),globals())
L=np.array(json.load(open(d/'lod-report.json'))['sun_east_up_south'],float);L[2]*=-1;L/=np.linalg.norm(L)
rows=[]
for dx in [0.,2.,-2.]:
 stat,ray=eval_view(180,dx);ids=np.flatnonzero(ray['category']==3);x,z=ray['x'][ids],ray['z'][ids]
 Hs=sample(H,x,z);pos=C+np.array([dx,0.]);eye=sample(H,pos[0:1],pos[1:2])[0]+1.65
 V=np.stack([pos[0]-x,np.full_like(x,eye)-Hs,pos[1]-z],axis=1);V/=np.linalg.norm(V,axis=1,keepdims=True)
 N=np.stack([-sample(sx,x,z),np.ones_like(x),sample(sy,x,z)],axis=1);N/=np.linalg.norm(N,axis=1,keepdims=True)
 i=np.rad2deg(np.arccos(np.clip(N@L,-1,1)));v=np.rad2deg(np.arccos(np.clip(np.sum(N*V,axis=1),-1,1)))
 # Only near-measured 30deg angle would have any empirical relevance;
 # ±2.5deg is an exploratory support screen, not authorized extrapolation.
 direct=(np.abs(i-30)<=2.5)&(v<=70)&(v>=15)
 recip=(np.abs(v-30)<=2.5)&(i<=70)&(i>=15)
 rows.append(dict(translation_model_m=dx,source_snow_rays=len(ids),incidence_percentile_deg=np.percentile(i,[5,50,95]).tolist(),view_percentile_deg=np.percentile(v,[5,50,95]).tolist(),direct_or_recip_near_grid_snow_fraction=float((direct|recip).mean()),whole_frame_near_grid_fraction=float((direct|recip).sum()/len(ray['category'])),source_exact_grid_only_no_extrapolation=True))
out=dict(scope='Approximate source-heightfield angular viability screen. Uses existing generic sun vector in source local coordinate orientation, not actual renderer or real snow BRF. ±2.5deg angle tolerance only diagnostic, not a render support claim; measured grid incidence 30deg. No real access/current condition.',rows=rows)
(d/'cp073-snow-angle-support.json').write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2))
