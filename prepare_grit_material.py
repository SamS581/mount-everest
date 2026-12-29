#!/usr/bin/env python3
"""CC0 generic lithic photoscan; physical scan scale, not local Everest data.
Fetch bounded 1K source maps and preserve exact source checksums.
"""
import json,hashlib,base64,io
from pathlib import Path
from urllib.request import Request,urlopen
from PIL import Image
import numpy as np
root=Path(__file__).parent;d=root/'data';cache=d/'material-cache';cache.mkdir(exist_ok=True)
ua={'User-Agent':'EverestExperience/0.10 (https://github.com/SamS581/mount-everest)'}
def metadata(kind):
 path=cache/f'rock_ground-{kind}.json'
 if not path.exists():
  path.write_bytes(urlopen(Request(f'https://api.polyhaven.com/{kind}/rock_ground',headers=ua),timeout=35).read())
 return json.loads(path.read_text())
f=metadata('files');info=metadata('info');assert info['dimensions']==[1500,1500] and 'Rob Tuytel' in info['authors']
src={};images={}
for name in ['Diffuse','nor_gl','Displacement','Rough','AO']:
 obj=f[name]['1k']['jpg'];path=cache/obj['url'].split('/')[-1]
 if not path.exists():
  data=urlopen(Request(obj['url'],headers=ua),timeout=40).read();path.write_bytes(data)
 raw=path.read_bytes();assert len(raw)==obj['size'] and hashlib.md5(raw).hexdigest()==obj['md5']
 with Image.open(io.BytesIO(raw)) as im:
  assert im.size==(1024,1024)
  images[name]=np.array(im.convert('RGB') if name in ('Diffuse','nor_gl') else im.convert('L'))
 src[name]={**obj,'sha256':hashlib.sha256(raw).hexdigest()}
 print(name,len(raw),flush=True)
def packed(x):
 a=np.ascontiguousarray(x,dtype=np.uint8);b=a.tobytes()
 return {'width':a.shape[1],'height':a.shape[0],'channels':a.shape[2] if a.ndim==3 else 1,'sha256':hashlib.sha256(b).hexdigest(),'b64':base64.b64encode(b).decode()}
# Actual 1K RGB diffuse and RG normals at original 1K sampling, rough/AO
# packed into third channel of normal and a smaller auxiliary image.
rgb=images['Diffuse'];N=images['nor_gl'];rough=images['Rough'];ao=images['AO'];disp=images['Displacement']
# Geometry needs only coarse sampled displacement; native camera-close shader
# uses high-resolution real normal/color. Normalize height range robustly.
lo,hi=np.quantile(disp,[.02,.98]);hd=np.clip((disp.astype(float)-lo)/max(hi-lo,1),0,1)
hd8=np.round(hd*255).astype(np.uint8)
def resize(a,n):return np.array(Image.fromarray(a).resize((n,n),Image.Resampling.LANCZOS))
NR=np.stack([N[:,:,0],N[:,:,1],rough],axis=-1)
aux=np.stack([resize(ao,256),resize(hd8,256),resize(rough,256)],axis=-1)
out={'color':packed(rgb),'normal':packed(NR),'aux':packed(aux),'height':packed(aux[:,:,1]),'physical_width_m':1.5,'height_amplitude_m':.062,'height_source_range_2_98':list(map(float,[lo,hi]))}
(d/'grit-material.json').write_text(json.dumps(out,separators=(',',':'))+'\n')
rep={'asset':'https://polyhaven.com/a/rock_ground','credit':'Rob Tuytel / Poly Haven','license':'CC0 https://polyhaven.com/license','api_dimensions_mm':info['dimensions'],'legacy_api_scale_tag':info.get('scale'),'physical_width_m':1.5,'source_resolution':[1024,1024],'maps':src,'stored_texture_shapes':{'color':[1024,1024,3],'normal_xy_rough':[1024,1024,3],'aux_ao_height_rough':[256,256,3],'geometry_height':[256,256]},'stored_checksums':{k:v['sha256'] for k,v in out.items() if isinstance(v,dict)},'inferred_height_amplitude_m':out['height_amplitude_m'],'source_quantiles':out['height_source_range_2_98'],'limits':'Generic high resolution CC0 scan is not an Everest survey, not mapped local stones. The published width 1.5m and API 1500mm dimensions take precedence over legacy 2Mx2M scale tag. Height amplitude inferred for plausible pebble material, no real geological measurement. Authored rotation/blend and edge constraints use world-space coordinates.'}
(d/'grit-material-report.json').write_text(json.dumps(rep,indent=2)+'\n')
