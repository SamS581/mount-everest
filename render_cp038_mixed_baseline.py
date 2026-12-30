#!/usr/bin/env python3
"""Actual frozen baseline at selected mixed-source scene camera, CP037 geometry."""
from pathlib import Path
p=Path(__file__).parent
s=(p/'render_cp037_snow_skin.py').read_text()
# The CP037 wrapper rewrites CP036 source file at runtime, now replace the
# target pose with the CP038 region file.
s=s.replace("'data/cp037-snow-skin-report.json'","'data/cp038-region-report.json'").replace("'egl-cp037-snow'","'egl-cp038-baseline'")
exec(compile(s,'<CP038 exact baseline>', 'exec'),{'__file__':str(p/'render_cp037_snow_skin.py')})
