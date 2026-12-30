#!/usr/bin/env python3
"""Only previously licensed/hash-verified generic CC0 sources; no local weather
or geology claim. No unlicensed geographic photograph/background."""
from pathlib import Path
import json,hashlib
from urllib.request import Request,urlopen
p=Path(__file__).parent;d=p/'data';out=d/'cp055-assets';out.mkdir(exist_ok=True)
sky=json.loads((d/'cp022-sky-hdr.json').read_text())['normal']
snow=json.loads((d/'materials-report.json').read_text())['material_sources']['snow_02'];height=json.loads((d/'cp037-snow-scan-report.json').read_text())
spec=[
 dict(name='generic-sky-source.hdr',url=sky['url'],bytes=sky['source_bytes'],sha256=sky['source_sha256'],credit=sky['credit'],license=sky['license']),
 dict(name='snow-diffuse.jpg',url=snow['diffuse']['url'],bytes=snow['diffuse']['bytes'],sha256=snow['diffuse']['sha256'],credit='Rob Tuytel / Poly Haven',license='CC0 https://polyhaven.com/license'),
 dict(name='snow-height.png',url=height['url'],bytes=height['source_bytes'],sha256=height['source_sha256'],credit='Rob Tuytel / Poly Haven',license='CC0 https://polyhaven.com/license')]
assert sum(q['bytes'] for q in spec)<7_700_000
for q in spec:
 f=out/q['name']
 if not f.exists():
  with urlopen(Request(q['url'],headers={'User-Agent':'EverestExperience scenic physical proof'}),timeout=60) as r:raw=r.read(q['bytes']+1)
  assert len(raw)==q['bytes'] and hashlib.sha256(raw).hexdigest()==q['sha256'];f.write_bytes(raw)
 assert f.stat().st_size==q['bytes'] and hashlib.sha256(f.read_bytes()).hexdigest()==q['sha256'];print(q['name'],q['bytes'],q['sha256'],flush=True)
(d/'cp055-source-acquisition.json').write_text(json.dumps(dict(scope='Generic CC0 photometric/texture sources only, exact original previously verified hashes. Not Everest site survey, photos/current weather or real-world guidance.',sources=spec),indent=2))
