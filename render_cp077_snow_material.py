#!/usr/bin/env python3
"""CP077 same world-shared material hypothesis, no new scope or geometry."""
from pathlib import Path
import sys,hashlib,json
p=Path(__file__).parent
assert json.load(open(p/'data/cp077-shared-surface-audit.json'))['gate']
assert not json.load(open(p/'data/cp076-mask-validation.json'))['gate']
f=p/'cp076-snow-material-template.html';assert hashlib.sha256(f.read_bytes()).hexdigest()=='f6a228edd6b3c79f1f37252697c15e18854d20682b0236078307c1b5d4111c48'
s=(p/'render_cp076_snow_material.py').read_text().replace('egl-cp076-','egl-cp077-')
sys.argv=[sys.argv[0],'candidate']+sys.argv[1:]
exec(compile(s,'<CP077 original material native scope, shared surface>', 'exec'),{'__file__':str(p/'render_cp076_snow_material.py')})
