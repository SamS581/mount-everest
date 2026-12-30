#!/usr/bin/env python3
from pathlib import Path
p=Path(__file__).parent
s=(p/'render_cp022_egl.py').read_text().replace('egl-cp022-hdr','egl-cp031-continuous').replace('cp022-hdr-template.html','cp031-continuous-template.html')
exec(compile(s,'<CP031 continuous material candidate>', 'exec'),{'__file__':str(p/'render_cp022_egl.py')})
