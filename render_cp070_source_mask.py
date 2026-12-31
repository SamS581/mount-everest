#!/usr/bin/env python3
"""Exact CP069 virtual eye source-mask native diagnostic, no physical render."""
from pathlib import Path
p=Path(__file__).parent
s=(p/'render_cp042_qa.py').read_text().replace('cp041-curved-template.html','cp070-source-mask-template.html')
s=s.replace("mode=sys.argv[1] if len(sys.argv)>1 else 'baseline'","mode='baseline'").replace("f'egl-cp042-{mode}'",repr('egl-cp070-source-mask'))
for k in ['vb','idx','color']:s=s.replace(f'cp041-curved-{k}.bin',f'cp068-combined-native-{k}.bin')
a="VV=json.loads((root/'data/cp040-peak-native-views.json').read_text())['highest_views'];camera['views']=[VV[i] for i in ([0,8,4,9] if '--all-high' not in __import__('sys').argv else range(len(VV)))]"
b="camera['views']=json.loads((root/'data/cp069-virtual-eye-report.json').read_text())['views']"
assert a in s;s=s.replace(a,b)
marker='getError=g(\'GetError\'""")';assert marker in s
s=s.replace(marker,"""A70=np.ascontiguousarray(np.array(Image.open(root/'data/cp070-source-class-atlas.png').convert('RGB')))
tex=U();genTex(1,C.byref(tex));activeTex(0x84C0+18);bindTex(0x0DE1,tex.value);pixelStore(0x0CF5,1);texImage(0x0DE1,0,0x8051,A70.shape[1],A70.shape[0],0,0x1907,0x1401,P(A70.ctypes.data))
for name,value in [(0x2801,0x2600),(0x2800,0x2600),(0x2802,0x812F),(0x2803,0x812F)]:texParam(0x0DE1,name,value)
"""+marker)
s=s.replace("uInt(getuni(program_,b'HdrSky'),16);drawEl","uInt(getuni(program_,b'HdrSky'),16);uInt(getuni(program_,b'CP070Class'),18);drawEl")
# Diagnostic may be mostly black; gate later uses explicit actual coverage.
s=s.replace("if mode=='distance-mask':","if True:")
exec(compile(s,'<CP070 native source support mask>', 'exec'),{'__file__':str(p/'render_cp042_qa.py')})
