#!/usr/bin/env python3
"""Actual paired source terrain views, unchanged physical model eye."""
from pathlib import Path
import sys
p=Path(__file__).parent
mode='candidate' if '--candidate' in sys.argv else 'baseline'
if '--siblings' in sys.argv:mode+='-siblings'
elif '--peak-siblings' in sys.argv:mode+='-peak-siblings'
s=(p/'render_cp042_qa.py').read_text().replace('cp041-curved-template.html','cp044-historic-debris-template.html')
s=s.replace("mode=sys.argv[1] if len(sys.argv)>1 else 'baseline'","mode='baseline'").replace("f'egl-cp042-{mode}'",repr('egl-cp047-'+mode))
for k in ['vb','idx','color']:s=s.replace(f'cp041-curved-{k}.bin',f'{("cp047-turned" if "--candidate" in sys.argv else "cp045-harmonic")}-{k}.bin')
if '--peak-siblings' not in sys.argv:
 a="VV=json.loads((root/'data/cp040-peak-native-views.json').read_text())['highest_views'];camera['views']=[VV[i] for i in ([0,8,4,9] if '--all-high' not in __import__('sys').argv else range(len(VV)))]"
 b="camera['views']=json.loads((root/'data/cp047-turn-views.json').read_text())['views']";assert a in s;s=s.replace(a,b)
else:s=s.replace("([0,8,4,9] if '--all-high' not in __import__('sys').argv else range(len(VV)))","range(len(VV))")
exec(compile(s,'<CP047 actual turned-landform matched views>', 'exec'),{'__file__':str(p/'render_cp042_qa.py')})
