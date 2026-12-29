#!/usr/bin/env python3
"""Compact actual CC0 photoscanned surface materials for illustrative terrain.
These assets are not photographs or measurements of Everest itself.
"""
import base64,hashlib,io,json
from urllib.request import Request,urlopen
from pathlib import Path
import numpy as np
from PIL import Image
root=Path(__file__).parent;d=root/'data';cache=d/'material-cache';cache.mkdir(exist_ok=True)
BASE="https://dl.polyhaven.org/file/ph-assets/Textures/jpg/1k/"
SOURCES={
 'snow_02':{'diff':('fc54766c6b36ff298699115a619d440b',325497),'nor_gl':('f16b5701f9ad521cdd6af10c1d6d2b48',1081858)},
 'rocks_ground_01':{'diff':('fa718717506e347adab8ec489be201ae',748640),'nor_gl':('50376427055fceb94f7567d76b4214fb',1394176)}
}
N=256
def fetch(asset,name,md5,size):
 url=f"{BASE}{asset}/{asset}_{name}_1k.jpg";p=cache/f"{asset}_{name}.jpg"
 if p.exists():raw=p.read_bytes()
 else:
  with urlopen(Request(url,headers={'User-Agent':'EverestExperience/0.2 (https://github.com/SamS581/mount-everest; terrain reference)' }),timeout=45)as r:raw=r.read()
  p.write_bytes(raw)
 assert len(raw)==size and hashlib.md5(raw).hexdigest()==md5
 with Image.open(io.BytesIO(raw)) as im:
  assert im.size==(1024,1024);img=np.array(im.convert('RGB').resize((N,N),Image.Resampling.LANCZOS),dtype=np.uint8)
 return img,dict(url=url,bytes=len(raw),md5=md5,sha256=hashlib.sha256(raw).hexdigest())
result={};report={'texture_size':N,'license':'CC0 https://polyhaven.com/license','credits':'3D assets from Poly Haven (https://polyhaven.com), free and CC0 thanks to donations: https://polyhaven.com/support-us','material_sources':{},'limits':'Representative 2m-square CC0 snow and angular ground rock scans by Rob Tuytel; not Everest-specific observations. Diffuse converted to luminance; normal xy retained and resampled. No false geographic texture registration.'}
for asset,items in SOURCES.items():
 img,meta=fetch(asset,'diff',*items['diff']);nor,nmeta=fetch(asset,'nor_gl',*items['nor_gl'])
 lum=np.round(img@np.array([.2126,.7152,.0722])).astype(np.uint8)
 # Store three channels: R diffuse luminance, G tangent normal x, B tangent normal y.
 # This is a compact authored texture representation derived from actual scans,
 # displayed only as local surface appearance, not geographical observations.
 rgb=np.ascontiguousarray(np.stack([lum,nor[:,:,0],nor[:,:,1]],axis=-1))
 sha=hashlib.sha256(rgb.tobytes()).hexdigest();med=float(np.median(lum))/255
 result[asset]=dict(width=N,height=N,encoding='RGB8: luminance, GL normal X, GL normal Y',median_luminance=med,sha256=sha,b64=base64.b64encode(rgb.tobytes()).decode())
 report['material_sources'][asset]=dict(asset_page=f'https://polyhaven.com/a/{asset}',author='Rob Tuytel',physical_width_m=2.,diffuse=meta,normal=nmeta,stored_sha256=sha,median_luminance=med)
(d/'materials.json').write_text(json.dumps(result,separators=(',',':'))+'\n')
(d/'materials-report.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
