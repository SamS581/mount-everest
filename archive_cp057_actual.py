#!/usr/bin/env python3
"""Archive actual CP057 pairs and source-class mask (not photographic accuracy)."""
from pathlib import Path
from PIL import Image,ImageDraw
import zipfile,hashlib,json,sys
p=Path(__file__).parent
modes=['mask'] if '--gate' in sys.argv else ['baseline','mask','ice']
files=[p/f'egl-cp057-{mode}-view-{i}.png' for mode in modes for i in range(1,4)]
assert all(f.is_file() for f in files)
manifest=[]
for mode in modes:
 for i in range(1,4):
  f=p/f'egl-cp057-{mode}-view-{i}.png';z=p/f'data/cp057-actual-{mode}-view-{i}.zip'
  with zipfile.ZipFile(z,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=5) as a:a.write(f,arcname=f.name)
  with zipfile.ZipFile(z) as a:assert a.testzip() is None and a.read(f.name)==f.read_bytes()
  manifest.append({'name':f.name,'sha256':hashlib.sha256(f.read_bytes()).hexdigest(),'archive':z.name,'archive_sha256':hashlib.sha256(z.read_bytes()).hexdigest(),'archive_bytes':z.stat().st_size})
(p/'data/cp057-actual-raw-manifest.json').write_text(json.dumps(manifest,indent=2))
if len(modes)>1:
 canvas=Image.new('RGB',(1200,3*260),(18,23,28));draw=ImageDraw.Draw(canvas)
 for k,mode in enumerate(modes):
  for j in range(3):
   f=p/f'egl-cp057-{mode}-view-{j+1}.png';w=Image.open(f).convert('RGB').resize((400,225),Image.Resampling.LANCZOS);canvas.paste(w,(k*400,j*260+28));draw.text((k*400+8,j*260+8),f'{mode} | model view {j+1}',fill='white')
 canvas.save(p/'proof/CP057-historical-class-actuals.jpg',quality=91)
print(json.dumps(manifest,indent=2))
