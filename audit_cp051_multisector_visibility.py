#!/usr/bin/env /usr/bin/python3
"""Current actual high-model coverage audit, deterministic complementary
candidate ranking by fixed cardinal scenes. Source-only, no real access."""
from pathlib import Path
p=Path(__file__).parent;k=(p/'audit_cp049_peak_visible_source.py').read_text()
k=k.replace("cp047-turned-dem.tif']","cp047-turned-dem.tif','cp049-landform-dem.tif']").replace("egl-cp049-peak-world-","egl-cp051-peak-world-").replace("cp049-peak-source-overlay-view-","cp051-peak-source-overlay-view-").replace("egl-cp047-candidate-peak-siblings-view-","egl-cp050-candidate-view-").replace("cp049-peak-visible-source-audit.json","cp051-multisector-visible-audit.json")
marker="exec(compile(s,'<CP049 actual high-peak source coverage>'";i=k.index(marker)
k=k[:i]+'''
mark="(d/'cp051-multisector-visible-audit.json').write_text";assert mark in s
s=s.replace(mark,"""# Keep up to eight per-sector candidates ranked on fixed actual source pixels.
# Geometry/source qualification gates applied separately before any selection.
R['sector_candidates']={}
for j in range(4):
 pool=[x for x in rank if x[3][j]>=10000 and x[3][j]==max(x[3])]
 R['sector_candidates'][str(j+1)]=[{'score':float(x[0]),'center_utm':[float(x[1]),float(x[2])],'pixel_counts':x[3],'median_abs_difference':x[4]} for x in pool[:8]]
"""+mark)
'''+k[i:]
exec(compile(k,'<CP051 actual complementary source rank>', 'exec'),{'__file__':str(p/'audit_cp049_peak_visible_source.py')})
