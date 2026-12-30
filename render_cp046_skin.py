#!/usr/bin/env python3
"""Native CP046 geometry-only visual gate, fixed and reanchored views.
No physical safe grounding/actual travel claim."""
from pathlib import Path
import sys,json
p=Path(__file__).parent
mode='fixed' if '--fixed' in sys.argv else 'siblings' if '--siblings' in sys.argv else 'peak-siblings' if '--peak-siblings' in sys.argv else 'detail-base' if '--detail-base' in sys.argv else 'detail-fixed' if '--detail-fixed' in sys.argv else 'reanchored'
s=(p/'render_cp042_qa.py').read_text().replace('cp041-curved-template.html','cp044-historic-debris-template.html')
s=s.replace("mode=sys.argv[1] if len(sys.argv)>1 else 'baseline'","mode='baseline'").replace("f'egl-cp042-{mode}'",repr('egl-cp046-'+mode))
for k in ['vb','idx','color']:s=s.replace(f'cp041-curved-{k}.bin',f'{("cp045-harmonic" if mode=="detail-base" else "cp046-skin")}-{k}.bin')
if mode!='peak-siblings':
 a="VV=json.loads((root/'data/cp040-peak-native-views.json').read_text())['highest_views'];camera['views']=[VV[i] for i in ([0,8,4,9] if '--all-high' not in __import__('sys').argv else range(len(VV)))]"
 b="camera['views']=json.loads((root/'data/cp046-eye-report.json').read_text())["+repr('prior_absolute_camera_views' if mode in ['fixed','detail-base','detail-fixed'] else 'views')+"]"
 if mode.startswith('detail-'):b+=";camera['views']=[dict(camera['views'][i],pitch=-.55) for i in [0,2]]"
 assert a in s;s=s.replace(a,b)
else:s=s.replace("([0,8,4,9] if '--all-high' not in __import__('sys').argv else range(len(VV)))","range(len(VV))")
exec(compile(s,'<CP046 actual native terrain visual gate>', 'exec'),{'__file__':str(p/'render_cp042_qa.py')})
if mode in ['fixed','detail-fixed']:
 f=p/f'egl-cp046-{mode}-report.json';r=json.load(open(f));q=json.load(open(p/'data/cp046-eye-report.json'));vv=q['views'] if mode=='fixed' else [q['views'][i] for i in [0,2]]
 for a,b in zip(r['actualRenders'],vv):a['cameraHeight_m']=b['fixed_prior_eye_new_ground_clearance_m']
 r['scope']+=' Fixed previous CP045 absolute eye, true new mesh clearance reported.'
 f.write_text(json.dumps(r,indent=2)+'\n')
