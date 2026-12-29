#!/usr/bin/env python3
import json
from spectral_atlas import make_atlas
from pathlib import Path
root=Path(__file__).parent
t=(root/'index-template.html').read_text()
data=json.loads((root/'data/lod-report.json').read_text())
for name in ['inner','coarse','seam']:
 data[name]=json.loads((root/'data'/f'lod-{name}.json').read_text())
data['mountain']=json.loads((root/'data/mountain-dem.json').read_text())
data['glacier']=json.loads((root/'data/glacier-relief.json').read_text())
data['nuptse']=json.loads((root/'data/nuptse-dem.json').read_text())
data['west']=json.loads((root/'data/west-vista-terrain.json').read_text())
grit=json.loads((root/'data/grit-material.json').read_text())
data['gritHeight']={**grit['height'],'amplitude_m':grit['height_amplitude_m']}
data['rockScans']=json.loads((root/'data/moraine-rock-scans.json').read_text())
data['moraine']=json.loads((root/'data/moraine-scene.json').read_text())
data['scenicVista']=json.loads((root/'data/scenic-vista.json').read_text())
materials=json.loads((root/'data/materials.json').read_text())
materials['satellite']=json.loads((root/'data/satellite-appearance.json').read_text())
materials['localSnow']=json.loads((root/'data/local-snow.json').read_text())
materials['mountainMaterial']=json.loads((root/'data/mountain-material.json').read_text())
materials['cliff']=json.loads((root/'data/cliff-material.json').read_text())
materials['glacierContext']=json.loads((root/'data/glacier-context-material.json').read_text())
materials['grit']={k:grit[k] for k in ('color','normal','aux','physical_width_m')}
materials['westVista']=make_atlas(root)
payloads={'TERRAIN_JSON_PLACEHOLDER':json.dumps(data,separators=(',',':')).replace('</','<\\/'),'MATERIAL_JSON_PLACEHOLDER':json.dumps(materials,separators=(',',':')).replace('</','<\\/'),'MESH_LOD_PLACEHOLDER':(root/'mesh-lod.js').read_text()}
for k,v in payloads.items():assert t.count(k)==1,k;t=t.replace(k,v)
(root/'everest.html').write_text(t)
print('Portable bytes:',(root/'everest.html').stat().st_size)
