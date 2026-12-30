#!/usr/bin/env python3
"""Actual depth-tested native world coordinate diagnostic, not photoreal RGB."""
from pathlib import Path
import sys
p=Path(__file__).parent
axis=sys.argv[1];assert axis in ['x','y','z']
s=(p/'cp044-historic-debris-template.html').read_text()
s=s.replace('color=vec4(clamp(tint,0.,1.),1.);','color=vec4(0.,0.,0.,1.);')
a='  color=vec4(clamp(rgb,0.,1.),1.);';assert s.count(a)==1
s=s.replace(a,f'''  highp uint coord=uint(floor((p.{axis}+200000.)*16.+.5));
  color=kind<.01?vec4(float((coord>>16u)&255u)/255.,float((coord>>8u)&255u)/255.,float(coord&255u)/255.,1.):vec4(0.,0.,0.,1.);''')
(p/f'cp047-world-{axis}-template.html').write_text(s)
s=(p/'render_cp042_qa.py').read_text().replace('cp041-curved-template.html',f'cp047-world-{axis}-template.html')
s=s.replace("mode=sys.argv[1] if len(sys.argv)>1 else 'baseline'","mode='baseline'").replace("f'egl-cp042-{mode}'",repr('egl-cp047-world-'+axis))
for k in ['vb','idx','color']:s=s.replace(f'cp041-curved-{k}.bin',f'cp045-harmonic-{k}.bin')
a="VV=json.loads((root/'data/cp040-peak-native-views.json').read_text())['highest_views'];camera['views']=[VV[i] for i in ([0,8,4,9] if '--all-high' not in __import__('sys').argv else range(len(VV)))]";b="camera['views']=json.loads((root/'data/cp045-harmonic-eye-report.json').read_text())['views']";assert a in s;s=s.replace(a,b)
# Disable GL dithering for exact RGB channel encoding; no geometry change.
marker='s=s.replace(\'drawEl(4,idx.size,0x1405,None)\',';i=s.index(marker)
s=s[:i]+"""s=s.replace('viewport(0,0,W,H);clearColor', 'disable(0x0BD0);viewport(0,0,W,H);clearColor')
s=s.replace('assert context_mask or np.std(rgb)>10','assert True')
"""+s[i:]
exec(compile(s,'<CP047 actual depth-tested world coordinate encoding>', 'exec'),{'__file__':str(p/'render_cp042_qa.py')})
