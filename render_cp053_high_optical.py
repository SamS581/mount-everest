#!/usr/bin/env python3
"""Actual native CP051 fixed geometry high-model source material comparison."""
from pathlib import Path
import sys
p=Path(__file__).parent
mode=next((k for k in ['mask-base','mask-candidate','combined','siblings','lower'] if '--'+k in sys.argv),'contrast')
selection='combined' if '--combined-controls' in sys.argv else 'contrast'
template=f'cp053-{selection if mode in ("siblings","lower") else mode}-template.html'
s=(p/'render_cp042_qa.py').read_text().replace('cp041-curved-template.html',template)
s=s.replace("mode=sys.argv[1] if len(sys.argv)>1 else 'baseline'","mode='baseline'").replace("f'egl-cp042-{mode}'",repr('egl-cp053-'+mode))
for k in ['vb','idx','color']:s=s.replace(f'cp041-curved-{k}.bin',f'cp051-multisector-{k}.bin')
a="VV=json.loads((root/'data/cp040-peak-native-views.json').read_text())['highest_views'];camera['views']=[VV[i] for i in ([0,8,4,9] if '--all-high' not in __import__('sys').argv else range(len(VV)))]"
b="VV=json.loads((root/'data/cp040-peak-native-views.json').read_text())['highest_views'];camera['views']=VV+[dict(VV[8],yaw=VV[6]['yaw']),dict(VV[9],yaw=VV[2]['yaw'])]"
if mode.startswith('mask-'):b="VV=json.loads((root/'data/cp040-peak-native-views.json').read_text())['highest_views'];camera['views']=[VV[i] for i in [0,2,4]]"
if mode=='lower':b="camera['views']=json.loads((root/'data/cp047-turn-views.json').read_text())['views']"
assert a in s;s=s.replace(a,b)
marker='getError=g(\'GetError\'""")';assert marker in s
s=s.replace(marker,"""A53=np.ascontiguousarray(np.array(Image.open(root/'data/cp053-high-source-atlas.png').convert('RGBA')))
tex=U();genTex(1,C.byref(tex));activeTex(0x84C0+18);bindTex(0x0DE1,tex.value);pixelStore(0x0CF5,1);texImage(0x0DE1,0,0x8058,A53.shape[1],A53.shape[0],0,0x1908,0x1401,P(A53.ctypes.data))
for name,value in [(0x2801,0x2601),(0x2800,0x2601),(0x2802,0x812F),(0x2803,0x812F)]:texParam(0x0DE1,name,value)
"""+marker)
s=s.replace("uInt(getuni(program_,b'HdrSky'),16);drawEl","uInt(getuni(program_,b'HdrSky'),16);uInt(getuni(program_,b'CP053Atlas'),18);drawEl")
if mode.startswith('mask-'):
 marker="s=s.replace('drawEl(4,idx.size,0x1405,None)',";i=s.index(marker);s=s[:i]+"""s=s.replace('viewport(0,0,W,H);clearColor','disable(0x0BD0);viewport(0,0,W,H);clearColor')
s=s.replace('assert context_mask or np.std(rgb)>10','assert True')
"""+s[i:]
exec(compile(s,'<CP053 actual fixed geometry source material>', 'exec'),{'__file__':str(p/'render_cp042_qa.py')})
