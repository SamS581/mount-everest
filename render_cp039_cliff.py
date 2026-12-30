#!/usr/bin/env python3
"""Actual native EGL proof of separate candidate preserving prior cameras."""
from pathlib import Path
p=Path(__file__).parent
s=(p/'render_cp038_mixed_candidate.py').read_text()
s=s.replace('egl-cp038-candidate','egl-cp039-cliff').replace('egl-cp038-siblings','egl-cp039-siblings').replace('egl-cp038-snow-siblings','egl-cp039-snow-siblings').replace('cp038-transition-template.html','cp039-cliff-template.html').replace('cp038-mixed-vb.bin','cp039-cliff-vb.bin').replace('cp038-mixed-idx.bin','cp039-cliff-idx.bin').replace('cp038-mixed-color.bin','cp039-cliff-color.bin').replace('data/cp038-mixed-surface-report.json','data/cp039-cliff-geometry-report.json')
mark="getError=g('GetError'\"\"\")"
# The embedded CP038 texture upload ends at the existing getError marker.
assert mark in s
s=s.replace(mark,'''for key,unit,isMask in [('cp039-cliff-mask.json',18,True),('cp039-cliff05-material.json',19,False)]:
 m39=json.loads((root/'data'/key).read_text());A39=np.frombuffer(base64.b64decode(m39['b64']),np.uint8)
 tex=U();genTex(1,C.byref(tex));activeTex(0x84C0+unit);bindTex(0x0DE1,tex.value);pixelStore(0x0CF5,1);texImage(0x0DE1,0,0x8051,m39['width'],m39['height'],0,0x1907,0x1401,P(A39.ctypes.data))
 for name,value in [(0x2801,0x2601 if isMask else 0x2703),(0x2800,0x2601),(0x2802,0x812F if isMask else 0x2901),(0x2803,0x812F if isMask else 0x2901)]:texParam(0x0DE1,name,value)
 if not isMask:mipmap(0x0DE1)
getError=g('GetError'""")''')
s=s.replace("uInt(getuni(program_,b'CP038Mask'),17);drawEl", "uInt(getuni(program_,b'CP038Mask'),17);uInt(getuni(program_,b'CP039Mask'),18);uInt(getuni(program_,b'CP039CliffTex'),19);drawEl")
exec(compile(s,'<CP039 native rock relief and source material>', 'exec'),{'__file__':str(p/'render_cp038_mixed_candidate.py')})
