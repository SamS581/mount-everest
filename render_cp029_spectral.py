#!/usr/bin/env python3
from pathlib import Path
p=Path(__file__).parent;s=(p/'render_cp022_egl.py').read_text().replace('egl-cp022-hdr','egl-cp029-spectral').replace('cp022-hdr-template.html','cp029-spectral-template.html').replace('data/cp022-sky-hdr.json','data/cp029-spectral-sky.json')
exec(compile(s,'<CP029 clear atmosphere>','exec'),{'__file__':str(p/'render_cp022_egl.py')})
