#!/usr/bin/env python3
"""Native actual render of a dated material study, CP043 geometry exact."""
from pathlib import Path
import sys
p=Path(__file__).parent
s=(p/'render_cp043_glacier.py').read_text()
s=s.replace("mode='candidate' if '--candidate' in sys.argv else 'baseline'","mode='candidate'") 
s=s.replace("s=(p/'render_cp042_qa.py').read_text()","s=(p/'render_cp042_qa.py').read_text().replace('cp041-curved-template.html', 'cp044-debris-mask-template.html' if '--mask' in sys.argv else 'cp044-historic-debris-template.html')")
s=s.replace("'egl-cp043-'+mode","('egl-cp044-mask' if '--mask' in sys.argv else 'egl-cp044-debris')")
exec(compile(s,'<CP044 actual dated material>', 'exec'),{'__file__':str(p/'render_cp043_glacier.py')})
