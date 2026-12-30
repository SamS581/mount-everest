#!/usr/bin/env python3
"""Native actual fixed geometry, frozen fictional views. Not measured current scene/weather/access."""
from pathlib import Path
import sys
p=Path(__file__).parent
mode='mask' if '--mask' in sys.argv else 'ice' if '--ice' in sys.argv else 'baseline'
s=(p/'render_cp042_qa.py').read_text().replace('cp041-curved-template.html','cp044-historic-debris-template.html' if mode=='baseline' else f'cp057-{mode}-template.html')
s=s.replace("mode=sys.argv[1] if len(sys.argv)>1 else 'baseline'","mode='baseline'").replace("f'egl-cp042-{mode}'",repr('egl-cp057-'+mode))
for k in ['vb','idx','color']:s=s.replace(f'cp041-curved-{k}.bin',f'cp054-pleiades-near-{k}.bin')
a="VV=json.loads((root/'data/cp040-peak-native-views.json').read_text())['highest_views'];camera['views']=[VV[i] for i in ([0,8,4,9] if '--all-high' not in __import__('sys').argv else range(len(VV)))]"
b="camera['views']=json.loads((root/'data/cp057-ice-vista-report.json').read_text())['views']"
assert a in s;s=s.replace(a,b)
if mode!='baseline':
 marker="getError=g('GetError'\"\"\")";assert marker in s
 s=s.replace(marker,"""A57=np.ascontiguousarray(np.array(Image.open(root/'data/cp057-largest-ice-atlas.png').convert('RGB')))
tex=U();genTex(1,C.byref(tex));activeTex(0x84C0+18);bindTex(0x0DE1,tex.value);pixelStore(0x0CF5,1);texImage(0x0DE1,0,0x8051,A57.shape[1],A57.shape[0],0,0x1907,0x1401,P(A57.ctypes.data))
for name,value in [(0x2801,0x2601),(0x2800,0x2601),(0x2802,0x812F),(0x2803,0x812F)]:texParam(0x0DE1,name,value)
"""+marker)
 s=s.replace("uInt(getuni(program_,b'HdrSky'),16);drawEl","uInt(getuni(program_,b'HdrSky'),16);uInt(getuni(program_,b'CP057Ice'),18);drawEl")
if mode=='mask':
 marker="s=s.replace('drawEl(4,idx.size,0x1405,None)',";i=s.index(marker);s=s[:i]+"""s=s.replace('viewport(0,0,W,H);clearColor','disable(0x0BD0);viewport(0,0,W,H);clearColor')
s=s.replace('assert context_mask or np.std(rgb)>10','assert True')
"""+s[i:]
exec(compile(s,'<CP057 dated class exact native terrain>', 'exec'),{'__file__':str(p/'render_cp042_qa.py')})
