#!/usr/bin/env python3
"""Actual CP050 angular sky and unchanged high-model eye, coherent new dated
native landforms in three sectors. No actual summit/access/route claim."""
from pathlib import Path
import sys
p=Path(__file__).parent
mode='baseline-east' if '--baseline-east' in sys.argv else 'siblings' if '--siblings' in sys.argv else 'lower' if '--lower' in sys.argv else 'candidate'
s=(p/'render_cp042_qa.py').read_text().replace('cp041-curved-template.html','cp050-horizon-template.html')
s=s.replace("mode=sys.argv[1] if len(sys.argv)>1 else 'baseline'","mode='baseline'").replace("f'egl-cp042-{mode}'",repr('egl-cp051-'+mode))
for k in ['vb','idx','color']:s=s.replace(f'cp041-curved-{k}.bin',f'{("cp049-landform" if mode=="baseline-east" else "cp051-multisector")}-{k}.bin')
a="VV=json.loads((root/'data/cp040-peak-native-views.json').read_text())['highest_views'];camera['views']=[VV[i] for i in ([0,8,4,9] if '--all-high' not in __import__('sys').argv else range(len(VV)))]"
b="VV=json.loads((root/'data/cp040-peak-native-views.json').read_text())['highest_views'];camera['views']=VV+[dict(VV[8],yaw=VV[6]['yaw']),dict(VV[9],yaw=VV[2]['yaw'])]"
if mode=='baseline-east':b="VV=json.loads((root/'data/cp040-peak-native-views.json').read_text())['highest_views'];camera['views']=[dict(VV[9],yaw=VV[2]['yaw'])]"
if mode=='lower':b="camera['views']=json.loads((root/'data/cp047-turn-views.json').read_text())['views']"
assert a in s;s=s.replace(a,b)
exec(compile(s,'<CP051 actual dated multisector panorama>', 'exec'),{'__file__':str(p/'render_cp042_qa.py')})
