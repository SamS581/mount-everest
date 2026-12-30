#!/usr/bin/env python3
"""Actual CP037 candidate: same five CP036 cameras/lighting/FOv, eye adjusted."""
from pathlib import Path
p=Path(__file__).parent
s=(p/'render_cp036_scenic_vista.py').read_text().replace('egl-cp036-scenic','egl-cp037-snow').replace('cp034-pleiades-vb.bin','cp037-snow-vb.bin').replace('cp034-pleiades-idx.bin','cp037-snow-idx.bin').replace('cp034-pleiades-color.bin','cp037-snow-color.bin').replace('data/cp036-scenic-vista.json','data/cp037-snow-skin-report.json')
exec(compile(s,'<CP037 exact snow skin>', 'exec'),{'__file__':str(p/'render_cp036_scenic_vista.py')})
