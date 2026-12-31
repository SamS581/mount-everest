#!/usr/bin/env python3
"""Source-only visibility screen of previously selected fictional sector.
No actual renderer, access path, route, current condition, or snow depth."""
from pathlib import Path
import json,hashlib
import numpy as np
from scipy.ndimage import map_coordinates,gaussian_filter
p=Path(__file__).parent
s=(p/'audit_cp068_virtual_ray_support.py').read_text()
a=s.index('views=[eval_view('); s=s[:a]
s=s.replace('W,Hpix=80,45','W,Hpix=120,68').replace('np.arange(254,1000.01,4)','np.arange(254,2500.01,4)')
s=s.replace('categories=np.zeros(len(direction),np.uint8)','categories=np.zeros(len(direction),np.uint8);worldx=np.full(len(direction),np.nan);worldz=np.full(len(direction),np.nan)')
s=s.replace('hval[j]=hv[hh]','hval[j]=hv[hh];worldx[j]=vx[hh];worldz[j]=vz[hh]')
s=s.replace(' return stats',' return stats,dict(distance=hit,x=worldx,z=worldz,category=categories)')
exec(compile(s,'<CP072 frozen fictional source screen>','exec'),globals())
# Slope and source-scale relief, only where full source mask can support
# finite-difference neighborhood. Gaussian scales are not a new DEM.
valid=np.isfinite(H)&(H>4000)&(H<9000);q=np.where(valid,H,0.);sy,sx=np.gradient(q,4.)
norm=np.hypot(sx,sy); sm=gaussian_filter(q,2)/np.maximum(gaussian_filter(valid.astype(float),2),1e-6)
res=np.abs(q-sm)
rows=[]
for dx in [0.,2.,-2.]:
 stat,ray=eval_view(180,dx);cat=ray['category'];ds=ray['distance'];n=len(ds);snow_ids=np.flatnonzero(cat==3)
 x,z=ray['x'][snow_ids],ray['z'][snow_ids]
 slope=np.rad2deg(np.arctan(sample(norm,x,z)));resid=sample(res,x,z)
 bins=[]
 for lo,hi in [(0,50),(50,150),(150,350),(350,750),(750,1500),(1500,2500)]:
  take=(ds[snow_ids]>=lo)&(ds[snow_ids]<hi)
  fov=2*np.tan(np.deg2rad(25))/450
  # projected vertical pixel footprint bound only, not exact native depth.
  if take.any():
   bins.append(dict(range_m=[lo,hi],rays=int(take.sum()),frame_fraction=float(take.sum()/n),native_slope_median_deg=float(np.median(slope[take])),native_scale_relief_median_m=float(np.median(resid[take])),native_scale_relief_p95_m=float(np.percentile(resid[take],95)),vertical_screen_footprint_approx_m=float(np.median(ds[snow_ids][take])*fov)))
  else:bins.append(dict(range_m=[lo,hi],rays=0,frame_fraction=0.))
 rows.append(dict(translation_model_m=dx,samples=n,source_snow_fraction=float(len(snow_ids)/n),bins=bins))
result=dict(scope='Approximate source-grid screen, not actual depth/native renderer; exact March2017 4m terrain and separately observed 2024 persistent SCL snow class. Native local relief residual is source-minus-smoothed retention, not independent height accuracy, snow depth, actual microstructure, current conditions, real route/access.',rows=rows)
out=d/'cp072-snow-landform-audit.json';out.write_text(json.dumps(result,indent=2));print(out.read_text())
