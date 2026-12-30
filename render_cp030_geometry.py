#!/usr/bin/env python3
"""Actual adaptive historic geometry proof, original compact materials."""
from pathlib import Path
p=Path(__file__).parent;s=(p/'render_cp016_historic.py').read_text()
s=s.replace("root/f'cp016-{historic_mode}-vb.bin'","root/'cp030-adaptive-vb.bin'").replace("root/f'cp016-{historic_mode}-idx.bin'","root/'cp030-adaptive-idx.bin'").replace("root/f'cp016-{historic_mode}-camera.json'","root/'cp030-adaptive-camera.json'")
s=s.replace("prefix='egl-cp016-'+('compact-' if compact else '')+historic_mode","prefix='egl-cp030-adaptive-geometry'")
exec(compile(s,'<CP030 adaptive historical geometry>', 'exec'),{'__file__':str(p/'render_cp016_historic.py')})
