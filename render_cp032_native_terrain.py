#!/usr/bin/env python3
from pathlib import Path
p=Path(__file__).parent
s=(p/'render_cp022_egl.py').read_text().replace('egl-cp022-hdr','egl-cp032-nepal').replace('cp022-hdr-template.html','cp022-day-template.html')
marker="exec(compile(s,'<CP022 native EGL>'"
i=s.index(marker)
s=s[:i]+'''s=s.replace("root/'mesh-vb.bin'","root/'cp032-nepal-vb.bin'").replace("root/'mesh-idx.bin'","root/'cp032-nepal-idx.bin'").replace("root/'scan-color.bin'","root/'cp032-nepal-color.bin'")
'''+s[i:]
exec(compile(s,'<CP032 native terrain wrapper>','exec'),{'__file__':str(p/'render_cp022_egl.py')})
