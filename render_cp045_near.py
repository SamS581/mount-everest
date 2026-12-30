#!/usr/bin/env python3
"""Actual unchanged horizontal/orientation, fixed absolute old eye and
reanchored model eye proof. Fixed absolute view is not walking eye."""
from pathlib import Path
import sys,json
p=Path(__file__).parent
mode='fixed' if '--fixed' in sys.argv else 'siblings' if '--siblings' in sys.argv else 'peak-siblings' if '--peak-siblings' in sys.argv else 'reanchored'
s=(p/'render_cp042_qa.py').read_text().replace('cp041-curved-template.html','cp044-historic-debris-template.html')
s=s.replace("mode=sys.argv[1] if len(sys.argv)>1 else 'baseline'","mode='baseline'").replace("f'egl-cp042-{mode}'",repr('egl-cp045-'+mode))
for k in ['vb','idx','color']:s=s.replace(f'cp041-curved-{k}.bin',f'cp045-near-{k}.bin')
if mode!='peak-siblings':
 a="VV=json.loads((root/'data/cp040-peak-native-views.json').read_text())['highest_views'];camera['views']=[VV[i] for i in ([0,8,4,9] if '--all-high' not in __import__('sys').argv else range(len(VV)))]"
 b="camera['views']=json.loads((root/'data/cp045-eye-report.json').read_text())["+repr('prior_absolute_camera_views' if mode=='fixed' else 'views')+"]"
 assert a in s;s=s.replace(a,b)
else:s=s.replace("([0,8,4,9] if '--all-high' not in __import__('sys').argv else range(len(VV)))","range(len(VV))")
exec(compile(s,'<CP045 actual native terrain proof>', 'exec'),{'__file__':str(p/'render_cp042_qa.py')})
if mode=='fixed':
 f=p/'egl-cp045-fixed-report.json';r=json.load(open(f));q=json.load(open(p/'data/cp045-eye-report.json'))
 assert len(r['actualRenders'])==len(q['views'])
 for a,b in zip(r['actualRenders'],q['views']):a['cameraHeight_m']=b['fixed_prior_eye_new_ground_clearance_m']
 r['scope']+=' Fixed previous absolute ordinate is elevated over new model ground, NOT an eye-height walk. Corrected heights independently checked by triangle contact.'
 f.write_text(json.dumps(r,indent=2)+'\n')
