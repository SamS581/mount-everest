#!/usr/bin/env python3
"""Native exact CP051 generic sun visibility trial (not WebGL runtime)."""
from pathlib import Path
import sys
p=Path(__file__).parent
mode='siblings' if '--siblings' in sys.argv else 'lower' if '--lower' in sys.argv else 'candidate'
s=(p/'render_cp042_qa.py').read_text().replace('cp041-curved-template.html','cp052-conservative-template.html')
s=s.replace("mode=sys.argv[1] if len(sys.argv)>1 else 'baseline'","mode='baseline'").replace("f'egl-cp042-{mode}'",repr('egl-cp052-'+mode))
for k in ['vb','idx','color']:s=s.replace(f'cp041-curved-{k}.bin',f'cp051-multisector-{k}.bin')
a="VV=json.loads((root/'data/cp040-peak-native-views.json').read_text())['highest_views'];camera['views']=[VV[i] for i in ([0,8,4,9] if '--all-high' not in __import__('sys').argv else range(len(VV)))]"
b="VV=json.loads((root/'data/cp040-peak-native-views.json').read_text())['highest_views'];camera['views']=VV+[dict(VV[8],yaw=VV[6]['yaw']),dict(VV[9],yaw=VV[2]['yaw'])]"
if mode=='lower':b="camera['views']=json.loads((root/'data/cp047-turn-views.json').read_text())['views']"
assert a in s;s=s.replace(a,b)
marker='getError=g(\'GetError\'""")';assert marker in s
s=s.replace(marker,"""A52=np.ascontiguousarray(np.array(Image.open(root/'data/cp052-sun-depth.png').convert('RGB')))
tex=U();genTex(1,C.byref(tex));activeTex(0x84C0+18);bindTex(0x0DE1,tex.value);pixelStore(0x0CF5,1);texImage(0x0DE1,0,0x8051,A52.shape[1],A52.shape[0],0,0x1907,0x1401,P(A52.ctypes.data))
for name,value in [(0x2801,0x2600),(0x2800,0x2600),(0x2802,0x812F),(0x2803,0x812F)]:texParam(0x0DE1,name,value)
"""+marker)
s=s.replace("uInt(getuni(program_,b'HdrSky'),16);drawEl","uInt(getuni(program_,b'HdrSky'),16);uInt(getuni(program_,b'CP052SunDepth'),18);drawEl")
exec(compile(s,'<CP052 actual terrain occlusion trial>', 'exec'),{'__file__':str(p/'render_cp042_qa.py')})
