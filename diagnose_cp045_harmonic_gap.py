#!/usr/bin/env /usr/bin/python3
"""Same original artifact-selected pixel rays after bounded gap continuation."""
from pathlib import Path
p=Path(__file__).parent;s=(p/'diagnose_cp045_gap.py').read_text().replace('cp045-near-vb.bin','cp045-harmonic-vb.bin').replace('cp045-near-idx.bin','cp045-harmonic-idx.bin').replace('cp045-eye-report.json','cp045-harmonic-eye-report.json').replace('cp045-first-gap-diagnostic.json','cp045-harmonic-gap-diagnostic.json').replace('Raised visible mound associated with source gap taper retaining old high coarse terrain.','Revised geometry using bounded inferred harmonic gaps; no measured truth in gaps.')
exec(compile(s,'<CP045 revised actual selected artifact rays>', 'exec'),{'__file__':str(p/'diagnose_cp045_gap.py')})
