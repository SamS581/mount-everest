#!/usr/bin/env python3
from pathlib import Path
import sys
p=Path(__file__).parent
tag='cp032-nepal' if '--baseline' in sys.argv else 'cp034-pleiades'
s=(p/'render_cp022_egl.py').read_text().replace('egl-cp022-hdr','egl-'+tag+'-mountain-pair').replace('cp022-hdr-template.html','cp022-day-template.html')
marker="exec(compile(s,'<CP022 native EGL>'"
i=s.index(marker)
s=s[:i]+'''
s=s.replace("root/'mesh-vb.bin'","root/"+repr(tag+"-vb.bin")).replace("root/'mesh-idx.bin'","root/"+repr(tag+"-idx.bin")).replace("root/'scan-color.bin'","root/"+repr(tag+"-color.bin"))
s=s.replace("camera=json.loads((root/'egl-camera.json').read_text())","camera=json.loads((root/'egl-camera.json').read_text());camera['views']=json.loads((root/'data/cp034-mountain-translation.json').read_text())['views']")
'''+s[i:]
exec(compile(s,'<CP034 native mountain fixed and translated>', 'exec'),{'__file__':str(p/'render_cp022_egl.py'),'tag':tag})
