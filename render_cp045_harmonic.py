#!/usr/bin/env python3
from pathlib import Path
p=Path(__file__).parent;s=(p/'render_cp045_near.py').read_text().replace('cp045-near-','cp045-harmonic-').replace('egl-cp045-','egl-cp045-harmonic-').replace('cp045-eye-report.json','cp045-harmonic-eye-report.json')
exec(compile(s,'<CP045 inferred gap actual comparative proof>', 'exec'),{'__file__':str(p/'render_cp045_near.py')})
