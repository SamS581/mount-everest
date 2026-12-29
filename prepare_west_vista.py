#!/usr/bin/env python3
"""Expose the existing native Mapzen source around a bounded virtual vista."""
import json,base64,hashlib
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import map_coordinates
d=Path(__file__).parent/'data';meta=json.loads((d/'lod-report.json').read_text());s=meta['step_m']
A=np.zeros((1024,1024),dtype=np.float32)
for j in range(4):
 for i in range(4):
  p=d/'source-cache'/f'12-{3035+i}-{1714+j}.png';raw=p.read_bytes();source=next(q for q in meta['tiles'] if q['url'].endswith(f'/{3035+i}/{1714+j}.png'))
  assert hashlib.sha256(raw).hexdigest()==source['sha256']
  im=np.asarray(Image.open(p)).astype(float);A[j*256:(j+1)*256,i*256:(i+1)*256]=im[:,:,0]*256+im[:,:,1]+im[:,:,2]/256-32768
R0,R1,C0,C1=488,568,200,256
R,C=np.meshgrid(np.arange(R0,R1+1),np.arange(C0,C1+1),indexing='ij')
gy,gx=np.gradient(A,s);norm=np.sqrt(1+gx*gx+gy*gy);nx=np.round(-gx/norm*127).astype(np.int8);nz=np.round(-gy/norm*127).astype(np.int8)
sun=np.array(meta['sun_east_up_south']);H=sun[[0,2]]/np.linalg.norm(sun[[0,2]]);tan=sun[1]/np.linalg.norm(sun[[0,2]])
z=A[R,C];h=np.full(z.shape,-10.)
for t in np.arange(1,6500/s,2):
 x=C+H[0]*t;y=R+H[1]*t;valid=(x>=0)&(x<=1023)&(y>=0)&(y<=1023)
 h=np.maximum(h,np.where(valid,(map_coordinates(A,[y,x],order=1,mode='nearest')-z-5)/(t*s),-10))
shadow=np.round(np.clip((tan-h+.02)/.045,0,1)*255).astype(np.uint8)
p=np.round(z).astype('<i2');channels=np.empty((*p.shape,5),dtype=np.uint8);channels[:,:,:2]=p.view(np.uint8).reshape(*p.shape,2);channels[:,:,2]=nx[R,C].view(np.uint8);channels[:,:,3]=nz[R,C].view(np.uint8);channels[:,:,4]=shadow
raw=channels.tobytes()
out=dict(R0=R0,R1=R1,C0=C0,C1=C1,width=C1-C0+1,height=R1-R0+1,sha256=hashlib.sha256(raw).hexdigest(),b64=base64.b64encode(raw).decode())
(d/'west-vista-terrain.json').write_text(json.dumps(out,separators=(',',':'))+'\n')
# Source continuity at the existing native centre and every retained coarse
# node. All same underlying source raster bytes; new grid is native not invented.
inner=json.loads((d/'lod-inner.json').read_text());old=np.frombuffer(base64.b64decode(inner['b64']),np.uint8).reshape(513,513,5);coarse=json.loads((d/'lod-coarse.json').read_text());co=np.frombuffer(base64.b64decode(coarse['b64']),np.uint8).reshape(256,256,5)
oldh=np.ascontiguousarray(old[:,:,:2]).view('<i2').reshape(513,513);coh=np.ascontiguousarray(co[:,:,:2]).view('<i2').reshape(256,256)
assert np.array_equal(p[:,-1],oldh[R0-256:R1-256+1,0]);assert np.array_equal(p[::4,::4],coh[R0//4:R1//4+1,C0//4:C1//4+1])
rep=dict(native_samples=int(z.size),step_m=s,extent_m=[(C1-C0)*s,(R1-R0)*s],height_range_m=[float(z.min()),float(z.max())],shared_native_border_count=R1-R0+1,retained_coarse_count=int(p[::4,::4].size),max_height_delta_m=0,limits='Existing Mapzen source raster at original native sample spacing. This bounded visual patch exposes more of the same actual source, no precise close foreground reconstruction or real-world navigation.')
(d/'west-vista-terrain-report.json').write_text(json.dumps(rep,indent=2)+'\n');print(json.dumps(rep,indent=2))
