#!/usr/bin/env python3
"""Actual candidate EGL on unchanged CP019 geometry, exact existing cameras."""
from pathlib import Path
p=Path(__file__).parent;s=(p/'render_egl.py').read_text()
s=s.replace('egl-cp019-angular','egl-cp022-hdr')
s=s.replace("src=(root/'index-template.html').read_text()","src=(root/'cp022-hdr-template.html').read_text()")
marker="getError=g('GetError'"
i=s.index(marker)
s=s[:i]+'''hdr=json.loads((root/'data/cp022-sky-hdr.json').read_text());a=np.frombuffer(base64.b64decode(hdr['b64']),np.uint8)
tex=U();genTex(1,C.byref(tex));activeTex(0x84C0+16);bindTex(0x0DE1,tex.value);pixelStore(0x0CF5,1);texImage(0x0DE1,0,0x8051,hdr['width'],hdr['height'],0,0x1907,0x1401,P(a.ctypes.data))
for name,value in [(0x2801,0x2703),(0x2800,0x2601),(0x2802,0x2901),(0x2803,0x2901)]:texParam(0x0DE1,name,value)
mipmap(0x0DE1)
'''+s[i:]
s=s.replace("else:drawArr(4,0,3)","else:uInt(getuni(program_,b'HdrSky'),16);drawArr(4,0,3)")
exec(compile(s,'<CP022 native EGL>', 'exec'),{'__file__':str(p/'render_egl.py')})
