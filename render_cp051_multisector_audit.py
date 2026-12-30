#!/usr/bin/env python3
"""Actual coordinate audit on unchanged CP049 high-model geometry.
No actual summit/access/current conditions."""
from pathlib import Path
p=Path(__file__).parent;s=(p/'render_cp049_peak_source_audit.py').read_text()
s=s.replace('cp049-peak-world-','cp051-peak-world-').replace("'cp047-turned-{k}.bin'","'cp049-landform-{k}.bin'")
exec(compile(s,'<CP051 actual high-model multi-sector audit>', 'exec'),{'__file__':str(p/'render_cp049_peak_source_audit.py')})
