#!/usr/bin/env python3
"""Actual native dated 4m geometry-only scene, old eye vs physically reanchored.
No real access/route/current conditions or browser claim."""
from pathlib import Path
import sys
p=Path(__file__).parent
mode='fixed' if '--fixed' in sys.argv else 'siblings' if '--siblings' in sys.argv else 'peak-siblings' if '--peak-siblings' in sys.argv else 'reanchored'
s=(p/'render_cp042_qa.py').read_text().replace('cp041-curved-template.html','cp044-historic-debris-template.html')
s=s.replace("mode=sys.argv[1] if len(sys.argv)>1 else 'baseline'","mode='baseline'").replace("f'egl-cp042-{mode}'",repr('egl-cp054-'+mode))
for k in ['vb','idx','color']:s=s.replace(f'cp041-curved-{k}.bin',f'cp054-pleiades-near-{k}.bin')
if mode!='peak-siblings':
 a="VV=json.loads((root/'data/cp040-peak-native-views.json').read_text())['highest_views'];camera['views']=[VV[i] for i in ([0,8,4,9] if '--all-high' not in __import__('sys').argv else range(len(VV)))]"
 b="camera['views']=json.loads((root/'data/cp054-eye-report.json').read_text())['views']"
 if mode=='fixed':b="camera['views']=json.loads((root/'data/cp054-eye-report.json').read_text())['prior_absolute_camera_views'];assert json.loads((root/'data/cp054-eye-report.json').read_text())['fixed_absolute_valid_count']==len(camera['views'])"
 assert a in s;s=s.replace(a,b)
else:s=s.replace("([0,8,4,9] if '--all-high' not in __import__('sys').argv else range(len(VV)))","range(len(VV))")
exec(compile(s,'<CP054 actual dated 4m near terrain>', 'exec'),{'__file__':str(p/'render_cp042_qa.py')})
