#!/usr/bin/env python3
"""Read bounded historical source evidence for a fictional visual composition.
No surveyed local morphology, real-time conditions, or operational navigation.
Run after the CP006/CP008 satellite acquisition scripts.
"""
from pathlib import Path
from osgeo import gdal
import numpy as np,json,hashlib,base64
d=Path(__file__).parent/'data';r,c=499,285;R0,R1=r-1,r+1;C0,C1=c-1,c+1
a=json.load(open(d/'lod-inner.json'));raw=base64.b64decode(a['b64']);assert hashlib.sha256(raw).hexdigest()==a['sha256']
v=np.frombuffer(raw,np.uint8).reshape(513,513,5);H=np.ascontiguousarray(v[:,:,:2]).view('<i2').reshape(513,513)
y0=int(np.floor((R0-410)*512/240));y1=int(np.ceil((R1-410)*512/240));x0=int(np.floor((C0-220)*512/240));x1=int(np.ceil((C1-220)*512/240))
rec={}
for date in ['2024-10-28','2024-11-07','2024-11-17']:
 p=d/'satellite-cache'/f'west-vista-{date}-scl.tif';ds=gdal.Open(str(p));z=ds.ReadAsArray()[y0:y1,x0:x1]
 audit=json.load(open(d/('west-autumn-source-audit.json' if date=='2024-10-28' else 'west-vista-spectral-acquisition.json')))
 expected=(audit if date=='2024-10-28' else audit['dates'])[date]['bands']['scl']['sha256'];sha=hashlib.sha256(p.read_bytes()).hexdigest();assert sha==expected
 cls,n=np.unique(z,return_counts=True)
 rec[date]={'source_sha256':sha,'window_xy':[x0,y0,x1,y1],'class_counts':{str(i):int(j) for i,j in zip(cls,n)},'values':z.tolist()}
q={'virtual_grid_col':c,'virtual_grid_row':r,'native_step_m':33.74669813433422,'physical_extent_m':[67.49339626866844]*2,'source_anchors_m':H[r-1-256:r+2-256,c-1-256:c+2-256].tolist(),'observations':rec,'limits':'Fictional scenic composition on coarse real geography, same public Mapzen/CP008 source DEM and registered Sentinel observations. SCL class 5 bare/nonvegetated and class 11 snow/ice are only broad appearance proxy; not local crevasse positions, geometry or fresh conditions. All sub-grid relief, rock and ice block geometry inferred. No real route or access recommendation.'}
(d/'moraine-scene.json').write_text(json.dumps(q,indent=2)+'\n');print(json.dumps(q,indent=2))
