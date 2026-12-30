#!/usr/bin/env python3
from pathlib import Path
p=Path(__file__).parent
s=(p/'render_cp032_native_terrain.py').read_text().replace('egl-cp032-nepal','egl-cp033-normal').replace('cp032-nepal-vb.bin','cp033-normal-vb.bin')
exec(compile(s,'<CP033 exact geometry normal experiment>','exec'),{'__file__':str(p/'render_cp032_native_terrain.py')})
