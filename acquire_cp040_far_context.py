#!/usr/bin/env python3
"""Bounded open Mapzen/AWS coarse far topography, official public Terrarium
tile endpoints. No current survey or local route data.
"""
from pathlib import Path
import urllib.request,json,hashlib
from io import BytesIO
from PIL import Image
from concurrent.futures import ThreadPoolExecutor
p=Path(__file__).parent;d=p/'data/cp040-far-tiles';d.mkdir(exist_ok=True)
def fn(z,x,y):
 url=f'https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png';name=f'{z}-{x}-{y}.png';f=d/name
 if not f.exists():
  # bounded source object, not a large external archive
  req=urllib.request.Request(url,headers={'User-Agent':'EverestExperience/0.40 (source terrain preview)'})
  with urllib.request.urlopen(req,timeout=35) as res:
   raw=res.read(500_001);assert len(raw)<500_001
  im=Image.open(BytesIO(raw));assert im.size==(256,256) and im.mode=='RGB'
  f.write_bytes(raw)
 raw=f.read_bytes();im=Image.open(BytesIO(raw));assert im.size==(256,256) and im.mode=='RGB'
 return {'z':z,'x':x,'y':y,'name':name,'url':url,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
jobs=[(z,x,y) for z,cx,cy in [(9,379,214),(8,189,107)] for y in range(cy-1,cy+2) for x in range(cx-1,cx+2)]
out=[]
with ThreadPoolExecutor(max_workers=2) as ex:
 for q in ex.map(lambda a:fn(*a),jobs):
  out.append(q);print(q['name'],q['bytes'],flush=True)
assert len(out)==18 and sum(q['bytes'] for q in out)<3_000_000
(p/'data/cp040-far-acquisition.json').write_text(json.dumps({'source':'Mapzen Terrain Tiles / AWS Open Data, public terrain sources SRTM, GMTED2010, ETOPO1, USGS / NOAA; source attribution per registry and Joerd docs.','registry':'https://registry.opendata.aws/terrain-tiles/','attribution':'https://github.com/tilezen/joerd/blob/master/docs/attribution.md','format':'Terrarium RGB(R*256+G+B/256-32768) in EPSG:3857','limit':'Coarse broad geographic context, not true local survey or current conditions; underlying source epochs/resolutions vary, z9/z8 grid spacings not native measured survey resolution.','total_bytes':sum(q['bytes'] for q in out),'tiles':out},indent=2)+'\n')
