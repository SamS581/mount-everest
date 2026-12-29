#!/usr/bin/env python3
"""Exact compact CP022 update for the existing extracted CP019 HTML.
Keeps the original HTML and all historical/lake files untouched."""
import re,json,hashlib,sys
from pathlib import Path
root=Path(__file__).parent
base=Path(sys.argv[1]) if len(sys.argv)>1 else root/'everest.html'
out=Path(sys.argv[2]) if len(sys.argv)>2 else base.with_name('everest-cp022.html')
src=base.read_bytes();assert hashlib.sha256(src).hexdigest()=='a48e13428cf55b46776655e452b90413c965c607e9a5acbdc3b708447f2012fb','Extract the verified CP019 portable first.'
text=src.decode();t=(root/'cp022-day-template.html').read_text()
def extract(name):return re.search(r'<script id="'+name+r'" type="application/json">([\s\S]*?)</script>',text).group(1)
terrain=extract('terrain-data');materials=json.loads(extract('material-data'));materials['hdrSky']=json.loads((root/'data/cp022-sky-hdr.json').read_text())
payloads={'TERRAIN_JSON_PLACEHOLDER':terrain,'MATERIAL_JSON_PLACEHOLDER':json.dumps(materials,separators=(',',':')).replace('</','<\\/'),'MESH_LOD_PLACEHOLDER':(root/'mesh-lod.js').read_text()}
for k,v in payloads.items():assert t.count(k)==1,k;t=t.replace(k,v)
b=t.encode();assert hashlib.sha256(b).hexdigest()=='8f45a56f897c0d605e0546dc32898c7fbad878b6c5669c1377200394c3e2624a','Unexpected output; no file written.'
assert out.resolve()!=base.resolve(),'Output must not overwrite your original.'
out.write_bytes(b);print('Verified CP022 portable:',out,hashlib.sha256(b).hexdigest())
