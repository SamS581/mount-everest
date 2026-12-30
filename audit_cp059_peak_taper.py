#!/usr/bin/env /usr/bin/python3
"""Source-only audit: native 8m dated peak maximum versus conservative gap taper.
No actual summit/access/current conditions or precise elevation claim."""
from pathlib import Path
import hashlib,json
from osgeo import gdal
from scipy.ndimage import distance_transform_edt
import numpy as np
p=Path(__file__).parent/'data';gdal.UseExceptions()
q=json.load(open(p/'cp040-summit-source-audit.json'));m=json.load(open(p/'cp040-peak-native-mesh-report.json'))
for n in ['dem','aux']:assert hashlib.sha256((p/f'cp040-summit-native-{n}.tif').read_bytes()).hexdigest()==q['source_crop_checksums'][n]
h=gdal.Open(str(p/'cp040-summit-native-dem.tif')).ReadAsArray();a=gdal.Open(str(p/'cp040-summit-native-aux.tif')).ReadAsArray();valid=(a[0]==1)&(a[1]>0)&(a[1]<=100)&np.isfinite(h)&(h>4000)&(h<9000)
d=distance_transform_edt(np.pad(valid,1))[1:-1,1:-1]*8
r,c=np.unravel_index(np.argmax(np.where(valid,h,-999)),h.shape);assert h[r,c]==q['published_source_crop_peak_m']
t=(np.clip((d[r,c]-8)/40,0,1));fade=t*t*(3-2*t)
max_by_margin=[]
for v in [0,8,16,24,32,40,48,56,64]:
 ok=valid&(d>=v)
 max_by_margin.append({'minimum_gap_distance_m':v,'source_cells':int(ok.sum()),'raw_max_m':float(h[ok].max()),'relative_scene_max_plus_existing_offset_m':float(h[ok].max()+q['scene_fixed_offset_m'])})
H=h[r-5:r+6,c-5:c+6];A=a[0,r-5:r+6,c-5:c+6];D=d[r-5:r+6,c-5:c+6];# actual source values only, separate non-native fill class
near=(A==2);dif=H[near]-h[r,c]
report=dict(scope='Dated 2002–2016 stereo source class and existing relative registration model only; no current summit surface/access/route or official elevation target.',source_hashes=q['source_crop_checksums'],raw_highest_qualified_source_m=float(h[r,c]),raw_highest_source_error_m=float(a[1,r,c]/10),raw_highest_valid_gap_distance_m=float(d[r,c]),gap_taper_at_raw_peak=float(fade),existing_source_gap_taper_m=m['source_mask_transition_m'],existing_relative_scene_offset_m=q['scene_fixed_offset_m'],existing_rendered_model_max_m=m['maximum_render_model_elevation_m'],max_by_gap_margin=max_by_margin,local_source_class2_cells=int(near.sum()),local_fill_relative_to_raw_peak_quantile_m=np.quantile(dif,[0,.1,.5,.9,1]).tolist(),local_source_patch_native_cells=int((A==1).sum()),local_source_patch_heights_m=H.tolist(),local_source_classes=A.tolist(),local_gap_distances_m=D.tolist(),selection='Reject forcing finer interpolation or restoring high source crest without independently corroborated support. High native source samples remain in the source ledger, excluded fill is not promoted. Neither raw nor rendered value is independent survey truth; no geometry altered.')
(p/'cp059-peak-taper-audit.json').write_text(json.dumps(report,indent=2));print(json.dumps({k:v for k,v in report.items() if not k.startswith('local_source_patch_heights') and k not in ('local_source_classes','local_gap_distances_m')},indent=2))
