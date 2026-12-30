#!/usr/bin/env python3
"""Single preregistered generic physical material correction. No new terrain,
no actual local snow/stone locations. Same broad source class coverage
approximately preserved with percentile threshold on generic scanned height."""
from pathlib import Path
import hashlib,json
import numpy as np
from PIL import Image
p=Path(__file__).parent;d=p/'data';a=d/'cp055-assets'
H=np.asarray(Image.open(a/'grit-height.png').convert('L'))
hist=np.bincount(H.ravel(),minlength=256);rank=(np.cumsum(hist)-.5*hist)/hist.sum()
rankimg=np.rint(rank[H]*255).astype(np.uint8);Image.fromarray(rankimg).save(a/'grit-height-rank.png')
# Source-only generic rank pairs: model approximate distribution of the
# existing phase blend without using a held photograph or actual render fit.
R=rankimg.astype(float).ravel()/255.;rng=np.random.default_rng(55127)
A,B=rng.choice(R,100000,replace=True),rng.choice(R,100000,replace=True)
pfrac=np.arange(256)/255.;T=np.arange(128)/127.
LUT=np.stack([np.quantile((1-t)*A+t*B,pfrac) for t in T],axis=0)
# Texture UV v increases from bottom; file first row top.
LUT8=np.rint(LUT[::-1]*255).astype(np.uint8);Image.fromarray(LUT8).save(a/'grit-snow-coverage-lut.png')
# Disjoint paired generic height samples, no site-level coverage claim.
rng=np.random.default_rng(55203);U,V=rng.choice(R,100000,replace=True),rng.choice(R,100000,replace=True)
rows=[]
for t in [0.,.25,.5,.75,1.]:
 z=(1-t)*U+t*V
 for f in [.10,.31,.50,.70,.90]:
  q=np.interp(f,pfrac,np.array([np.interp(t,T,LUT[:,k]) for k in range(256)]))
  y=np.clip((q-z+.04)/.08,0,1);smooth=y*y*y*(y*(y*6-15)+10)
  rows.append(dict(phase=t,desired_fraction=f,estimated_generic_continuous_fraction=float(smooth.mean()),abs_error=float(abs(smooth.mean()-f))))
r=dict(scope='Generic real CC0 grit height rank texture and approximate phase-mixed coverage model, not actual snow depth, local stone position, or observed site material. Same broad source fractional coverage; bounded near-debris implementation only.',rank_source_sha256=hashlib.sha256((a/'grit-height.png').read_bytes()).hexdigest(),rank_png_sha256=hashlib.sha256((a/'grit-height-rank.png').read_bytes()).hexdigest(),coverage_lut_sha256=hashlib.sha256((a/'grit-snow-coverage-lut.png').read_bytes()).hexdigest(),source_rank_training_pairs=100000,held_independent_generic_pairs=100000,mean_abs_generic_fraction_error=float(np.mean([x['abs_error'] for x in rows])),max_abs_generic_fraction_error=float(max(x['abs_error'] for x in rows)),tests=rows,mask_transition_rank_half_width=.04,near_fade_m=[80,200],source_scan_width_m=1.5,source_height_model_amplitude_inferred=True)
(d/'cp055-material-separation-report.json').write_text(json.dumps(r,indent=2));print(json.dumps({k:v for k,v in r.items() if k!='tests'},indent=2))
