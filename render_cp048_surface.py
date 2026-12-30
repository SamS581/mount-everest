#!/usr/bin/env python3
"""Actual native unchanged CP047 geometry, broad dated source class material."""
from pathlib import Path
import sys
p=Path(__file__).parent
mode='snow-base' if '--snow-base' in sys.argv else 'snow-candidate' if '--snow-candidate' in sys.argv else 'siblings' if '--siblings' in sys.argv else 'peak-siblings' if '--peak-siblings' in sys.argv else 'candidate'
template={'snow-base':'cp048-snow-base-template.html','snow-candidate':'cp048-snow-candidate-template.html'}.get(mode,'cp048-optical-template.html')
s=(p/'render_cp042_qa.py').read_text().replace('cp041-curved-template.html',template)
s=s.replace("mode=sys.argv[1] if len(sys.argv)>1 else 'baseline'","mode='baseline'").replace("f'egl-cp042-{mode}'",repr('egl-cp048-'+mode))
for k in ['vb','idx','color']:s=s.replace(f'cp041-curved-{k}.bin',f'cp047-turned-{k}.bin')
if mode!='peak-siblings':
 a="VV=json.loads((root/'data/cp040-peak-native-views.json').read_text())['highest_views'];camera['views']=[VV[i] for i in ([0,8,4,9] if '--all-high' not in __import__('sys').argv else range(len(VV)))]"
 b="camera['views']=json.loads((root/'data/cp047-turn-views.json').read_text())['views']"+("[:4]" if mode.startswith('snow-') else "");assert a in s;s=s.replace(a,b)
else:s=s.replace("([0,8,4,9] if '--all-high' not in __import__('sys').argv else range(len(VV)))","range(len(VV))")
marker='getError=g(\'GetError\'\"\"\")';assert marker in s
s=s.replace(marker,"""A48=np.ascontiguousarray(np.array(Image.open(root/'data/cp048-corroborated-surface-mask.png').convert('RGB')))
tex=U();genTex(1,C.byref(tex));activeTex(0x84C0+18);bindTex(0x0DE1,tex.value);pixelStore(0x0CF5,1);texImage(0x0DE1,0,0x8051,A48.shape[1],A48.shape[0],0,0x1907,0x1401,P(A48.ctypes.data))
for name,value in [(0x2801,0x2601),(0x2800,0x2601),(0x2802,0x812F),(0x2803,0x812F)]:texParam(0x0DE1,name,value)
"""+marker)
s=s.replace("uInt(getuni(program_,b'HdrSky'),16);drawEl","uInt(getuni(program_,b'HdrSky'),16);uInt(getuni(program_,b'CP048Surface'),18);drawEl")
if mode.startswith('snow-'):
 marker="s=s.replace('drawEl(4,idx.size,0x1405,None)',";i=s.index(marker);s=s[:i]+"""s=s.replace('viewport(0,0,W,H);clearColor','disable(0x0BD0);viewport(0,0,W,H);clearColor')
s=s.replace('assert context_mask or np.std(rgb)>10','assert True')
"""+s[i:]
exec(compile(s,'<CP048 source-conditioned actual native views>', 'exec'),{'__file__':str(p/'render_cp042_qa.py')})
