#!/usr/bin/env python3
"""Actual highest-model scenic panorama candidate, exact prior eye and
additional west translated companion, no true summit/access claim."""
from pathlib import Path
import sys
p=Path(__file__).parent;use='--candidate' in sys.argv
mode='candidate' if use else 'baseline'
if '--siblings' in sys.argv:mode+='-siblings'
elif '--lower' in sys.argv:mode+='-lower'
s=(p/'render_cp042_qa.py').read_text().replace('cp041-curved-template.html','cp044-historic-debris-template.html')
s=s.replace("mode=sys.argv[1] if len(sys.argv)>1 else 'baseline'","mode='baseline'").replace("f'egl-cp042-{mode}'",repr('egl-cp049-'+mode))
for k in ['vb','idx','color']:s=s.replace(f'cp041-curved-{k}.bin',f'{("cp049-landform" if use else "cp047-turned")}-{k}.bin')
a="VV=json.loads((root/'data/cp040-peak-native-views.json').read_text())['highest_views'];camera['views']=[VV[i] for i in ([0,8,4,9] if '--all-high' not in __import__('sys').argv else range(len(VV)))]"
b="VV=json.loads((root/'data/cp040-peak-native-views.json').read_text())['highest_views'];camera['views']=VV+[dict(VV[8],yaw=VV[6]['yaw'])]"
if '--lower' in sys.argv:b="camera['views']=json.loads((root/'data/cp047-turn-views.json').read_text())['views']"
assert a in s;s=s.replace(a,b)
exec(compile(s,'<CP049 actual dated peak landform>', 'exec'),{'__file__':str(p/'render_cp042_qa.py')})
