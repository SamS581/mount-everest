#!/usr/bin/env /usr/bin/python3
"""Recover exact CP019 packed source payloads from prior immutable portable.
No mesh build. Local adapter uses byte-verified embedded West atlas instead
of redundantly retrieving its equivalent source texture input files."""
from pathlib import Path
import json,hashlib,gzip,re,base64
p=Path(__file__).parent;d=p/'data';d.mkdir(exist_ok=True)
sha=lambda b:hashlib.sha256(b).hexdigest()
g=b''.join((p/f'everest-cp019.html.gz.part-0{i}').read_bytes() for i in range(3))
assert sha(g)=='8059d52cde8779e0eb25943207b20c74c66f1aa3c31089a50becda25181cda72'
html=gzip.decompress(g);assert sha(html)=='a48e13428cf55b46776655e452b90413c965c607e9a5acbdc3b708447f2012fb';(p/'everest.html').write_bytes(html)
text=html.decode()
def tag(name):
 m=re.search(r'<script id="'+name+r'" type="application/json">([\s\S]*?)</script>',text);assert m;return json.loads(m.group(1))
terrain=tag('terrain-data');material=tag('material-data');proof=[]
def nested(a,path):
 if isinstance(a,dict):
  if 'b64' in a and 'sha256' in a:
   b=base64.b64decode(a['b64']);assert sha(b)==a['sha256'],path
   proof.append(dict(path=path,bytes=len(b),sha256=a['sha256']))
  for k,v in a.items():nested(v,path+'.'+k)
 elif isinstance(a,list):
  for i,v in enumerate(a):nested(v,path+f'.{i}')
nested(terrain,'terrain-data');nested(material,'material-data')
def output(name,obj):
 q=d/name;q.write_text(json.dumps(obj,separators=(',',':')))
 return dict(path='data/'+name,sha256=sha(q.read_bytes()),bytes=q.stat().st_size)
asset=[]
asset.append(output('materials.json',{k:material[k] for k in ('snow_02','rocks_ground_01')}))
for key,n in [('satellite','satellite-appearance.json'),('localSnow','local-snow.json'),('mountainMaterial','mountain-material.json'),('cliff','cliff-material.json'),('glacierContext','glacier-context-material.json'),('westVista','cp064-embedded-west-atlas.json')]:
 asset.append(output(n,material[key]))
grit=dict(material['grit']);height=dict(terrain['gritHeight']);grit['height_amplitude_m']=height.pop('amplitude_m');grit['height']=height
asset.append(output('grit-material.json',grit))
# Renderer expects original make_atlas(root) return format. Exact portable
# already stores the generated atlas and each decoded texture's original SHA.
# This is a local adapter in a sparse reconstruction workspace only; no
# repository source spectral_atlas.py edits or parameter changes.
adapter=p/'spectral_atlas.py'
assert not adapter.exists() or 'CP064 byte-exact embedded atlas adapter' in adapter.read_text()
adapter.write_text('''# CP064 byte-exact embedded atlas adapter, local reconstruction only.\nimport json,hashlib,base64\ndef make_atlas(root):\n a=json.loads((root/'data/cp064-embedded-west-atlas.json').read_text())\n for k in ('mask','tint','shadow'):\n  b=base64.b64decode(a[k]['b64']);assert hashlib.sha256(b).hexdigest()==a[k]['sha256']\n return a\n''')
r={'scope':'Exact previously verified CP019 compressed artifact and embedded semantic texture/geometry payload reconstruction; no new source, no mesh build and no browser/runtime claim. Local renderer data adapter returns exact embedded atlas bytes.','gzip_sha256':sha(g),'html_sha256':sha(html),'decoded_payloads':proof,'reconstructed_material_data_files':asset,'local_adapter_sha256':sha(adapter.read_bytes())}
(d/'cp064-unpack-report.json').write_text(json.dumps(r,indent=2));print('exact payloads',len(proof),'recovered renderer data bytes',sum(q['bytes'] for q in asset))
