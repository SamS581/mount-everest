#!/usr/bin/env python3
from pathlib import Path
p=Path(__file__).parent
s=(p/'render_cp032_native_terrain.py').read_text().replace('egl-cp032-nepal','egl-cp034-pleiades').replace('cp032-nepal-vb.bin','cp034-pleiades-vb.bin').replace('cp032-nepal-idx.bin','cp034-pleiades-idx.bin').replace('cp032-nepal-color.bin','cp034-pleiades-color.bin')
exec(compile(s,'<CP034 exact March2017 native mesh>', 'exec'),{'__file__':str(p/'render_cp032_native_terrain.py')})
