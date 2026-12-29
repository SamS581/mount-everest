#!/usr/bin/env python3
from pathlib import Path
p=Path(__file__).parent;s=(p/'render_cp022_egl.py').read_text().replace('egl-cp022-hdr','egl-cp022-selected').replace('cp022-hdr-template.html','cp022-selected-template.html').replace('cp022-sky-hdr.json','cp022-sky-selected.json')
exec(compile(s,'<CP022 selected renderer>', 'exec'),{'__file__':str(p/'render_cp022_egl.py')})
