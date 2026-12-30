#!/usr/bin/env python3
"""One actual turned candidate coordinate view, compare original same-pose source support."""
from pathlib import Path
p=Path(__file__).parent;s=(p/'render_cp047_source_audit.py').read_text().replace("'egl-cp047-world-'+axis","'egl-cp047-candidate-world-'+axis").replace("cp045-harmonic-{k}.bin","cp047-turned-{k}.bin").replace("['views']\";assert a in s;s=s.replace(a,b)","['views'][3:4]\";assert a in s;s=s.replace(a,b)")
exec(compile(s,'<CP047 actual candidate source coordinate diagnostic>', 'exec'),{'__file__':str(p/'render_cp047_source_audit.py')})
