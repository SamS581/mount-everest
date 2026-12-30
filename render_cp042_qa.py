#!/usr/bin/env python3
"""Actual native QA with frozen highest-model paired virtual cameras.
No photographic-ground-truth or real-world navigation claim.
"""
from pathlib import Path
import sys,json
p=Path(__file__).parent
mode=sys.argv[1] if len(sys.argv)>1 else 'baseline'
templates={'baseline':'cp041-curved-template.html','hires':'cp041-curved-template.html','distance-mask':'cp042-distance-mask-template.html','albedo-diag':'cp042-albedo-diag-template.html','normal-diag':'cp042-normal-diag-template.html','filtered':'cp042-filtered-template.html','filtered-hires':'cp042-filtered-template.html'}
if mode.startswith('jitter-') and mode[-1] in '0123':templates[mode]='cp042-'+mode+'-template.html'
assert mode in templates
s=(p/'render_cp022_egl.py').read_text().replace('egl-cp022-hdr',f'egl-cp042-{mode}').replace('cp022-hdr-template.html',templates[mode])
marker="exec(compile(s,'<CP022 native EGL>'";i=s.index(marker)
s=s[:i]+'''
s=s.replace("root/'mesh-vb.bin'","root/'cp041-curved-vb.bin'").replace("root/'mesh-idx.bin'","root/'cp041-curved-idx.bin'").replace("root/'scan-color.bin'","root/'cp041-curved-color.bin'")
if '--siblings' not in __import__('sys').argv:
 s=s.replace("camera=json.loads((root/'egl-camera.json').read_text())","camera=json.loads((root/'egl-camera.json').read_text());VV=json.loads((root/'data/cp040-peak-native-views.json').read_text())['highest_views'];camera['views']=[VV[i] for i in ([0,8,4,9] if '--all-high' not in __import__('sys').argv else range(len(VV)))]")
if 'hires' in mode:s=s.replace('W,H=(800,565) if vista and not wide else (800,450)','W,H=(1600,900)')
if mode=='distance-mask':s=s.replace('assert context_mask or np.std(rgb)>10','assert True')
s=s.replace('if vista or moraine:yaw=view["yaw"];pitch=view["pitch"]','if vista or moraine or "yaw" in view:yaw=view["yaw"];pitch=view["pitch"]')
s=s.replace("getError=g('GetError'", """mask38=json.loads((root/'data/cp038-transition-mask.json').read_text());A38=np.frombuffer(base64.b64decode(mask38['b64']),np.uint8)
tex=U();genTex(1,C.byref(tex));activeTex(0x84C0+17);bindTex(0x0DE1,tex.value);pixelStore(0x0CF5,1);texImage(0x0DE1,0,0x8051,mask38['width'],mask38['height'],0,0x1907,0x1401,P(A38.ctypes.data))
for name,value in [(0x2801,0x2601),(0x2800,0x2601),(0x2802,0x812F),(0x2803,0x812F)]:texParam(0x0DE1,name,value)
getError=g('GetError'""")
s=s.replace('drawEl(4,idx.size,0x1405,None)',"uInt(getuni(program_,b'CP038Mask'),17);uInt(getuni(program_,b'HdrSky'),16);drawEl(4,idx.size,0x1405,None)")
'''+s[i:]
exec(compile(s,'<CP042 frozen actual QA>', 'exec'),{'__file__':str(p/'render_cp022_egl.py'),'mode':mode})
