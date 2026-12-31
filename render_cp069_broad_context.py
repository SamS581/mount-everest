#!/usr/bin/env python3
"""Native actual fictional scene comparison only, not browser/runtime, actual
terrain accuracy/current conditions, physical access or routing."""
from pathlib import Path
import sys
p=Path(__file__).parent;mode=sys.argv[1] if len(sys.argv)>1 else 'candidate'
assert mode in ('prior','candidate','fixed')
s=(p/'render_cp042_qa.py').read_text().replace('cp041-curved-template.html','cp044-historic-debris-template.html')
s=s.replace("mode=sys.argv[1] if len(sys.argv)>1 else 'baseline'","mode='baseline'").replace("f'egl-cp042-{mode}'",repr('egl-cp069-'+mode))
prefix='cp051-multisector' if mode=='prior' else 'cp068-combined-native'
for k in ['vb','idx','color']:s=s.replace(f'cp041-curved-{k}.bin',f'{prefix}-{k}.bin')
a="VV=json.loads((root/'data/cp040-peak-native-views.json').read_text())['highest_views'];camera['views']=[VV[i] for i in ([0,8,4,9] if '--all-high' not in __import__('sys').argv else range(len(VV)))]"
b="Q68=json.loads((root/'data/cp069-virtual-eye-report.json').read_text());camera['views']=Q68['views']"
if mode in ('prior','fixed'):b+=";camera['views']=[dict(v,eye=v['prior_eye']) for v in camera['views']]"
if mode=='fixed':b+=";assert Q68['same_absolute_eye_old_to_new_valid']"
assert a in s;s=s.replace(a,b)
exec(compile(s,'<CP069 actual broader-context virtual sector>', 'exec'),{'__file__':str(p/'render_cp042_qa.py')})
