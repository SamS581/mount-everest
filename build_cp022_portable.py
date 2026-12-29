#!/usr/bin/env python3
"""Build selected normal daytime environment portable from exact old assets.
The CP019 builder and historical/datable lake sources remain unchanged."""
from pathlib import Path
p=Path(__file__).parent
s=(p/'build_portable.py').read_text().replace('index-template.html','cp022-day-template.html').replace("root/'everest.html'","root/'everest-cp022.html'")
s=s.replace("payloads={'TERRAIN_JSON_PLACEHOLDER'","materials['hdrSky']=json.loads((root/'data/cp022-sky-hdr.json').read_text())\npayloads={'TERRAIN_JSON_PLACEHOLDER'")
exec(compile(s,'<CP022 portable>', 'exec'),{'__file__':str(p/'build_portable.py')})
