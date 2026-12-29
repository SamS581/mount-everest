#!/usr/bin/env python3
from pathlib import Path
p=Path(__file__).parent
s=(p/'render_cp022_egl.py').read_text().replace('egl-cp022-hdr','egl-cp026-material').replace('cp022-hdr-template.html','cp026-material-template.html')
exec(compile(s,'<CP026 material renderer>', 'exec'),{'__file__':str(p/'render_cp022_egl.py')})
