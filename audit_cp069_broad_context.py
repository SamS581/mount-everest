#!/usr/bin/env python3
"""Single deterministic broader-context screen reusing CP068 source geometry.
No change of virtual source point or material; no real access/route."""
from pathlib import Path
p=Path(__file__).parent
s=(p/'audit_cp068_virtual_ray_support.py').read_text()
old="best=sorted(views,key=lambda x:(not x['qualified'],-x['coverage_quality_score'],x['heading_index']))[0]"
new="best=sorted(views,key=lambda x:(not x['qualified'],-x['mid_native_frame_fraction'],x['heading_index']))[0]"
assert s.count(old)==1;s=s.replace(old,new)
s=s.replace("candidate_gate_pass=all(x['qualified'] for x in selected)","candidate_gate_pass=all(x['qualified'] and x['mid_native_frame_fraction']>=.25 for x in selected)")
s=s.replace("gate='Each fixed and ±2m virtual source-grid translation must have ≥10% near bare, ≥30% full native, ≥5% mid native and ≥8m supported height relief.'","gate='Same largest-component virtual source point and original candidate heading qualification. Choose maximum supported mid-range coverage among already qualified headings, index tie-break. Every fixed and ±2m modeled translation requires ≥10% near bare, ≥30% full native, ≥25% mid native and ≥8m supported height relief.'")
s=s.replace("'cp068-virtual-ray-support.json'","'cp069-broad-context-ray-support.json'")
exec(compile(s,'<CP069 broader source-only virtual criterion>', 'exec'),{'__file__':str(p/'audit_cp068_virtual_ray_support.py')})
