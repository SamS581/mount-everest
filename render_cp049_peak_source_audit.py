#!/usr/bin/env python3
"""CP047 optional dated high-peak model panoramic depth coordinate audit.
No actual summit access, conditions, climbing advice or real route."""
from pathlib import Path
p=Path(__file__).parent;s=(p/'render_cp047_source_audit.py').read_text().replace('cp047-world-','cp049-peak-world-').replace('egl-cp047-world-','egl-cp049-peak-world-').replace('cp045-harmonic-{k}.bin','cp047-turned-{k}.bin')
a="camera['views']=json.loads((root/'data/cp045-harmonic-eye-report.json').read_text())['views']"
b="VV=json.loads((root/'data/cp040-peak-native-views.json').read_text())['highest_views'];camera['views']=[VV[i] for i in [0,2,4,6,8,9]]"
assert a in s;s=s.replace(a,b)
exec(compile(s,'<CP049 native actual panorama coordinate audit>', 'exec'),{'__file__':str(p/'render_cp047_source_audit.py')})
