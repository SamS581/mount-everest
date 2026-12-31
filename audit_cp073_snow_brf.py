#!/usr/bin/env python3
"""Lab measured common red-visible angular transfer; no real scene reflectance claim."""
from pathlib import Path
import numpy as np,json,hashlib
from scipy.spatial import cKDTree
p=Path('.');d=p/'data';a=json.load(open(d/'cp073-pangaea-optical-acquisition.json'))
def load(f):
 x=d/'cp073-pangaea-optical'/f;m=next(v for v in a['files'] if v['name'].endswith('/'+f));assert hashlib.sha256(x.read_bytes()).hexdigest()==m['sha256'];t=np.loadtxt(x)
 return t[(t[:,0]==.7)&(t[:,3]==30.)&np.isfinite(t[:,4])]
# Common actual visible red band 700nm and incidence 30deg; no extrapolation
# to other bands or directions. Train S2/S3 related snow; hold all S1 separate
# preparation/2012. Each sample's mean across common measured common angles
# removed to test only transferable angular distribution, not absolute color.
S={k:load(f) for k,f in [('S1','2012_run2a'),('S2','2013_run2a'),('S3','2013_run2a_ech2a')]}
M={k:{(float(row[1]),float(row[2])):float(row[4]) for row in v} for k,v in S.items()}
keys=sorted(set(M['S1'])&set(M['S2'])&set(M['S3']));assert len(keys)>=20
values={k:np.array([M[k][x] for x in keys]) for k in M}
# Account only for shape; uniform sampled-angle mean (not hemisphere albedo).
norm={k:v/v.mean() for k,v in values.items()}
y=norm['S1'];pred=(norm['S2']+norm['S3'])/2
rmse=lambda x:float(np.sqrt(np.mean((x-y)**2)))
base=rmse(np.ones_like(y));fit=rmse(pred)
report=dict(scope='Actual CC BY4 laboratory BRF measured sample transfer only, common 700nm, 30deg incidence, exact grid intersection. S2 and S3 are related, S1 is separate 2012 sample, entire S1 held. Mean-normalized angular pattern, not calibrated broadband albedo or actual Everest snow. No extrapolation to unmeasured illumination/view angles.',source='Dumont et al. 2021, doi:10.1594/PANGAEA.935028; associated article doi:10.5194/tc-15-3921-2021',samples={k:dict(rows=len(S[k]),common_mean=float(values[k].mean()),min=float(values[k].min()),max=float(values[k].max())) for k in S},common_angles=len(keys),holdout_rmse_Lambertian=base,holdout_rmse_mean_angular=fit,relative_error_reduction=1-fit/base,gate='>=20 common measured angular pairs, >=10% held RMSE reduction vs Lambertian relative factor 1, held relative RMSE <=0.08; scene support separately requires exact illumination range, no extrapolation',lab_transfer_pass=bool(len(keys)>=20 and fit<=.08 and fit<.9*base),common_angle_pairs=keys,held_relative_700nm=y.tolist(),trained_relative_700nm=pred.tolist())
(d/'cp073-snow-brf-transfer.json').write_text(json.dumps(report,indent=2));print({k:v for k,v in report.items() if k not in ('common_angle_pairs','held_relative_700nm','trained_relative_700nm')})
