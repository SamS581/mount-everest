#!/usr/bin/env python3
"""Actual shader and unchanged dated geometry; predeclared new virtual pose."""
from pathlib import Path
p=Path(__file__).parent
s=(p/'render_cp022_egl.py').read_text().replace('egl-cp022-hdr','egl-cp036-scenic').replace('cp022-hdr-template.html','cp022-day-template.html')
marker="exec(compile(s,'<CP022 native EGL>'";i=s.index(marker)
s=s[:i]+'''
s=s.replace("root/'mesh-vb.bin'","root/'cp034-pleiades-vb.bin'").replace("root/'mesh-idx.bin'","root/'cp034-pleiades-idx.bin'").replace("root/'scan-color.bin'","root/'cp034-pleiades-color.bin'")
s=s.replace("camera=json.loads((root/'egl-camera.json').read_text())","camera=json.loads((root/'egl-camera.json').read_text());camera['views']=[camera['views'][2]]+json.loads((root/'data/cp036-scenic-vista.json').read_text())['views']")
s=s.replace('if vista or moraine:yaw=view["yaw"];pitch=view["pitch"]','if vista or moraine or "yaw" in view:yaw=view["yaw"];pitch=view["pitch"]')
'''+s[i:]
exec(compile(s,'<CP036 native scenic camera>', 'exec'),{'__file__':str(p/'render_cp022_egl.py')})
