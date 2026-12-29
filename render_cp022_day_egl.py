#!/usr/bin/env python3
from pathlib import Path
p=Path(__file__).parent;s=(p/'render_cp022_egl.py').read_text().replace('egl-cp022-hdr','egl-cp022-day').replace('cp022-hdr-template.html','cp022-day-template.html')
exec(compile(s,'<CP022 scoped day renderer>', 'exec'),{'__file__':str(p/'render_cp022_egl.py')})
