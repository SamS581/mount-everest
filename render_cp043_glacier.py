#!/usr/bin/env python3
"""Actual native same-pose optional dated glacier terrain comparison."""
from pathlib import Path
import sys
p=Path(__file__).parent
mode='candidate' if '--candidate' in sys.argv else 'baseline'
s=(p/'render_cp042_qa.py').read_text()
s=s.replace('mode=sys.argv[1] if len(sys.argv)>1 else \'baseline\'',"mode='baseline'")
s=s.replace("f'egl-cp042-{mode}'",repr('egl-cp043-'+mode+('-siblings' if '--siblings' in sys.argv else '-peak-siblings' if '--peak-siblings' in sys.argv else '')))
s=s.replace("VV=json.loads((root/'data/cp040-peak-native-views.json').read_text())['highest_views'];camera['views']=[VV[i] for i in ([0,8,4,9] if '--all-high' not in __import__('sys').argv else range(len(VV)))]","camera['views']=json.loads((root/'data/cp043-glacier-views.json').read_text())['views']")
if '--peak-siblings' in sys.argv:
 s=s.replace("data/cp043-glacier-views.json').read_text())['views']","data/cp040-peak-native-views.json').read_text())['highest_views']")
if mode=='candidate':
 for k in ['vb','idx','color']:s=s.replace(f'cp041-curved-{k}.bin',f'cp043-glacier-{k}.bin')
exec(compile(s,'<CP043 same posed dated native terrain>', 'exec'),{'__file__':str(p/'render_cp042_qa.py')})
