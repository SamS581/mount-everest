#!/usr/bin/env python3
"""Actual matched CP038 candidate: shared source support and material mask."""
from pathlib import Path
import sys
p=Path(__file__).parent
s=(p/'render_cp022_egl.py').read_text().replace('egl-cp022-hdr','egl-cp038-candidate').replace('cp022-hdr-template.html','cp038-transition-template.html')
if '--siblings' in sys.argv:s=s.replace('egl-cp038-candidate','egl-cp038-siblings')
if '--snow-siblings' in sys.argv:s=s.replace('egl-cp038-candidate','egl-cp038-snow-siblings')
marker="exec(compile(s,'<CP022 native EGL>'";i=s.index(marker)
s=s[:i]+'''
s=s.replace("root/'mesh-vb.bin'","root/'cp038-mixed-vb.bin'").replace("root/'mesh-idx.bin'","root/'cp038-mixed-idx.bin'").replace("root/'scan-color.bin'","root/'cp038-mixed-color.bin'")
if not ('--siblings' in __import__('sys').argv):
 s=s.replace("camera=json.loads((root/'egl-camera.json').read_text())","camera=json.loads((root/'egl-camera.json').read_text());camera['views']=[camera['views'][2]]+json.loads((root/'data/cp038-mixed-surface-report.json').read_text())['views']")
if '--snow-siblings' in __import__('sys').argv:
 s=s.replace('data/cp038-mixed-surface-report.json','data/cp037-snow-skin-report.json')
s=s.replace('if vista or moraine:yaw=view["yaw"];pitch=view["pitch"]','if vista or moraine or "yaw" in view:yaw=view["yaw"];pitch=view["pitch"]')
s=s.replace("getError=g('GetError'", """mask38=json.loads((root/'data/cp038-transition-mask.json').read_text());A38=np.frombuffer(base64.b64decode(mask38['b64']),np.uint8)
tex=U();genTex(1,C.byref(tex));activeTex(0x84C0+17);bindTex(0x0DE1,tex.value);pixelStore(0x0CF5,1);texImage(0x0DE1,0,0x8051,mask38['width'],mask38['height'],0,0x1907,0x1401,P(A38.ctypes.data))
for name,value in [(0x2801,0x2601),(0x2800,0x2601),(0x2802,0x812F),(0x2803,0x812F)]:texParam(0x0DE1,name,value)
getError=g('GetError'""")
s=s.replace('drawEl(4,idx.size,0x1405,None)',"uInt(getuni(program_,b'CP038Mask'),17);drawEl(4,idx.size,0x1405,None)")
'''+s[i:]
exec(compile(s,'<CP038 actual native transition>', 'exec'),{'__file__':str(p/'render_cp022_egl.py')})
