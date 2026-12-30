#!/usr/bin/env python3
"""Optional candidate geometry in all eleven pre-existing CP034 scene view poses."""
from pathlib import Path
p=Path(__file__).parent
s=(p/'render_cp034_pleiades.py').read_text().replace('egl-cp034-pleiades','egl-cp037-siblings').replace('cp034-pleiades-vb.bin','cp037-snow-vb.bin').replace('cp034-pleiades-idx.bin','cp037-snow-idx.bin').replace('cp034-pleiades-color.bin','cp037-snow-color.bin')
exec(compile(s,'<CP037 eleven sibling views>', 'exec'),{'__file__':str(p/'render_cp034_pleiades.py')})
