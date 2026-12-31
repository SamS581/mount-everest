#!/usr/bin/env python3
"""Exact actual pixel source-support/eligibility boundary analysis, not site map."""
from pathlib import Path
import numpy as np,json,hashlib
from PIL import Image
from scipy.ndimage import binary_dilation,distance_transform_edt
p=Path('.');expected=json.load(open(p/'data/cp070-material-actual-validation.json'))
def sha(f):return hashlib.file_digest(f.open('rb'),'sha256').hexdigest()
rows=[]
for i in range(1,4):
 old=p/f'egl-cp069-candidate-view-{i}.png';new=p/f'egl-cp070-source-material-view-{i}.png';mask=p/f'egl-cp070-source-mask-view-{i}.png'
 e=expected['rows'][i-1];assert sha(old)==e['prior_sha256'] and sha(new)==e['candidate_sha256'] and sha(mask)==e['mask_sha256']
 a,b,m=[np.array(Image.open(x).convert('RGB')) for x in [old,new,mask]]
 bare,snow,eligible=[m[:,:,k]>127 for k in range(3)]
 assert (eligible&~bare).sum()==0 and (bare&snow).sum()==0
 # Outer edge of eligibility where support ends or optical class changes.
 edge=binary_dilation(eligible,iterations=1)&~eligible
 edge_near=binary_dilation(eligible,iterations=4)&~eligible
 # Inner edge class adjacency: nearby pixel may remain source-confirmed bare but
 # footprint or distance falls outside the original candidate's physical gate.
 dist=distance_transform_edt(~eligible)
 dn=np.abs(a.astype(np.int16)-b.astype(np.int16)).mean(axis=-1)
 y=np.array([.2126,.7152,.0722])
 ao=a@y;bo=b@y
 row=dict(view=i,edge_pixels=int(edge.sum()),edge_bare=int((edge&bare).sum()),edge_snow=int((edge&snow).sum()),edge_unknown=int((edge&~(bare|snow)).sum()),edge4_pixels=int(edge_near.sum()),edge4_bare_fraction=float((edge_near&bare).sum()/max(1,edge_near.sum())),whole_frame_bare_but_not_close=float((bare&~eligible).mean()),outside_bare_near_eligible_pixels=int((bare&~eligible&(dist<=15)).sum()),inside_eligible_luma_prior=float(ao[eligible].mean()),inside_eligible_luma_candidate=float(bo[eligible].mean()),eligible_mean_delta=float(dn[eligible].mean()))
 rows.append(row)
print(json.dumps(rows,indent=2))
(p/'data/cp071-material-interface-audit.json').write_text(json.dumps(dict(scope='Exact actual same-pose pixel adjacency only, not site class accuracy or ground access. Class-confirmed bare outside original eligibility can be limited by screen footprint/distance, separate from class support. Unknown outside remains unknown.',rows=rows),indent=2))
