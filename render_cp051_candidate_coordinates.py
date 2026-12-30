#!/usr/bin/env python3
"""CP051 actual three affected cardinal depth-coordinate frames."""
from pathlib import Path
p=Path(__file__).parent;k=(p/'render_cp051_multisector_audit.py').read_text()
# Underlying wrapper changes coordinate labels and source geometry before
# compile. Override only current audit frame selection and exact mesh.
mark="exec(compile(s,'<CP051 actual high-model multi-sector audit>'";i=k.index(mark)
k=k[:i]+'''
s=s.replace("cp051-peak-world-","cp051-candidate-world-").replace("cp049-landform-{k}.bin","cp051-multisector-{k}.bin").replace("[0,2,4,6,8,9]","[0,2,4]")
'''+k[i:]
exec(compile(k,'<CP051 current three sector coordinates>', 'exec'),{'__file__':str(p/'render_cp051_multisector_audit.py')})
