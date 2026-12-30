#!/usr/bin/env python3
"""Actual candidate west high-peak coordinate diagnostic."""
from pathlib import Path
p=Path(__file__).parent;s=(p/'render_cp049_peak_source_audit.py').read_text()
s=s.replace("cp049-peak-world-","cp049-candidate-world-").replace("'cp047-turned-{k}.bin'","'cp049-landform-{k}.bin'").replace("[0,2,4,6,8,9]","[6]")
exec(compile(s,'<CP049 actual west source consistency>', 'exec'),{'__file__':str(p/'render_cp049_peak_source_audit.py')})
