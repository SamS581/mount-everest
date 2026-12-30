#!/usr/bin/env /usr/bin/python3
"""Actual highest-model west sphere rays against same fitting source, no survey accuracy."""
from pathlib import Path
p=Path(__file__).parent;s=(p/'audit_cp047_candidate_visibility.py').read_text()
for a,b in {"cp047-visible-source-audit.json":"cp049-peak-visible-source-audit.json","cp047-turned-dem.tif":"cp049-landform-dem.tif","cp047-turned-aux.tif":"cp049-landform-aux.tif","cp047-turned-source-report.json":"cp049-landform-source-report.json","('world',4)":"('peak-world',4)","egl-cp047-":"egl-cp049-","cp047-actual-source-fit-report.json":"cp049-actual-source-fit-report.json","CP047-common-source-interior-mask.png":"CP049-common-source-interior-mask.png","qual=M&M0&(clear>90)&(fade>48)":"qual=M&M0&(clear>90)&(fade>48)&(np.abs(source-y-5000)<=100.)"}.items():
 assert a in s,a;s=s.replace(a,b)
exec(compile(s,'<CP049 actual source-consistent area fit>', 'exec'),{'__file__':str(p/'audit_cp047_candidate_visibility.py')})
