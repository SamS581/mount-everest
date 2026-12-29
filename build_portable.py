#!/usr/bin/env python3
import json
from pathlib import Path
root=Path(__file__).parent
t=(root/'index-template.html').read_text()
data=json.loads((root/'data/terrain.json').read_text())
assert t.count('TERRAIN_JSON_PLACEHOLDER') == 1
(root/'everest.html').write_text(t.replace('TERRAIN_JSON_PLACEHOLDER',json.dumps(data,separators=(',',':')).replace('</','<\\/')))
print('Portable bytes:',(root/'everest.html').stat().st_size)
