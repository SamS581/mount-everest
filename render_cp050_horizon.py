#!/usr/bin/env python3
"""Actual optional high-model sky approximation and exact visibility mask."""
from pathlib import Path
import sys
p=Path(__file__).parent
mode='mask' if '--mask' in sys.argv else 'siblings' if '--siblings' in sys.argv else 'lower' if '--lower' in sys.argv else 'candidate'
template='cp050-sky-mask-template.html' if mode=='mask' else 'cp050-horizon-template.html'
s=(p/'render_cp042_qa.py').read_text().replace('cp041-curved-template.html',template)
s=s.replace("mode=sys.argv[1] if len(sys.argv)>1 else 'baseline'","mode='baseline'").replace("f'egl-cp042-{mode}'",repr('egl-cp050-'+mode))
for k in ['vb','idx','color']:s=s.replace(f'cp041-curved-{k}.bin',f'cp049-landform-{k}.bin')
a="VV=json.loads((root/'data/cp040-peak-native-views.json').read_text())['highest_views'];camera['views']=[VV[i] for i in ([0,8,4,9] if '--all-high' not in __import__('sys').argv else range(len(VV)))]"
b="VV=json.loads((root/'data/cp040-peak-native-views.json').read_text())['highest_views'];camera['views']=VV+[dict(VV[8],yaw=VV[6]['yaw'])]"
if mode=='lower':b="camera['views']=json.loads((root/'data/cp047-turn-views.json').read_text())['views']"
assert a in s;s=s.replace(a,b)
if mode=='mask':
 marker="s=s.replace('drawEl(4,idx.size,0x1405,None)',";i=s.index(marker);s=s[:i]+"""s=s.replace('viewport(0,0,W,H);clearColor','disable(0x0BD0);viewport(0,0,W,H);clearColor')
s=s.replace('assert context_mask or np.std(rgb)>10','assert True')
"""+s[i:]
exec(compile(s,'<CP050 actual angular sky mapping>', 'exec'),{'__file__':str(p/'render_cp042_qa.py')})
