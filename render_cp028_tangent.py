#!/usr/bin/env python3
"""Actual CP028 GLES3 same-view comparisons, no browser or access claims."""
from pathlib import Path
import sys
p=Path(__file__).parent;detail='--baseline' not in sys.argv
s=(p/'render_cp022_egl.py').read_text()
s=s.replace('egl-cp022-hdr','egl-cp028-tangent-detail' if detail else 'egl-cp028-vista-baseline').replace('cp022-hdr-template.html','cp028-tangent-template.html' if detail else 'cp022-day-template.html')
# Transform the nested native EGL source before compilation, retaining actual
# prior baseline exactly, same camera and new downward framing.
marker="exec(compile(s,'<CP022 native EGL>'"
i=s.index(marker);s=s[:i]+'''
if detail:
 s=s.replace("root/'mesh-vb.bin'","root/'cp028-vista-vb.bin'").replace("root/'mesh-idx.bin'","root/'cp028-vista-idx.bin'").replace("root/'scan-color.bin'","root/'cp028-vista-color.bin'").replace("root/'shadow-raster.bin'","root/'cp028-vista-shadow.bin'")
 s=s.replace("n*n*camera.get('patchCount',3)*2","n*n*5*2").replace("n,n*camera.get('patchCount',3),0","n,n*5,0")
if '--siblings' not in __import__('sys').argv:
 s=s.replace("camera['vista'] if vista","json.loads((root/'data/cp028-vista-report.json').read_text())['views'] if vista")
'''+s[i:]
exec(compile(s,'<CP028 native wrapper>','exec'),{'__file__':str(p/'render_cp022_egl.py'),'detail':detail})
