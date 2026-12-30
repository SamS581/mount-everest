#!/usr/bin/env python3
"""Actual frozen peak views from exact CP038 previous mesh and material."""
from pathlib import Path
p=Path(__file__).parent
s=(p/'render_cp038_mixed_candidate.py').read_text().replace('egl-cp038-candidate','egl-cp040-peak-baseline').replace('data/cp038-mixed-surface-report.json','data/cp040-peak-baseline.json')
# keep CP038 qualified material (not CP039 rejected) and old camera sibling
exec(compile(s,'<CP040 frozen approximate model summit>', 'exec'),{'__file__':str(p/'render_cp038_mixed_candidate.py')})
