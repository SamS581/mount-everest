#!/usr/bin/env python3
"""Generic CC0 cliff material at its actual 8.1m scan width, not Everest imagery."""
import json,hashlib,base64,io
from pathlib import Path
from urllib.request import Request,urlopen
from PIL import Image
import numpy as np
root=Path(__file__).parent;d=root/'data';cache=d/'material-cache';cache.mkdir(exist_ok=True)
name='marble_cliff_06'
urls={k:f'https://dl.polyhaven.org/file/ph-assets/Textures/jpg/1k/{name}/{name}_{k}_1k.jpg' for k in ['diff','nor_gl']}
assets={};images={}
for k,u in urls.items():
 p=cache/f'{name}_{k}_1k.jpg'
 if not p.exists():
  raw=urlopen(Request(u,headers={'User-Agent':'EverestExperience/0.5 (https://github.com/SamS581/mount-everest)'}),timeout=45).read();p.write_bytes(raw)
 else: raw=p.read_bytes()
 with Image.open(io.BytesIO(raw)) as im:
  assert im.size==(1024,1024),im.size
  images[k]=np.array(im.convert('RGB').resize((512,512),Image.Resampling.LANCZOS))
 assets[k]={'url':u,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
img=images['diff'];normal=images['nor_gl'];lum=np.round(img@np.array([.2126,.7152,.0722])).astype(np.uint8)
rgb=np.ascontiguousarray(np.stack([lum,normal[:,:,0],normal[:,:,1]],axis=-1));raw=rgb.tobytes()
out=dict(width=512,height=512,median_luminance=float(np.median(lum))/255,physical_width_m=8.1,sha256=hashlib.sha256(raw).hexdigest(),b64=base64.b64encode(raw).decode())
(d/'cliff-material.json').write_text(json.dumps(out,separators=(',',':'))+'\n')
(d/'cliff-material-report.json').write_text(json.dumps(dict(asset='https://polyhaven.com/a/marble_cliff_06',author='Amal Kumar',license='CC0 https://polyhaven.com/license',physical_width_m=8.1,sources=assets,packed_sha256=out['sha256'],limits='Representative CC0 weathered marble cliff scan, not measured Everest geology, relative luminance and normals only.'),indent=2)+'\n')
print(json.dumps(assets,indent=2))
