#!/usr/bin/env /usr/bin/python3
"""Exact source RGBE solar-lobe qualification, generic nonlocal sky only."""
from pathlib import Path
import json,hashlib,io
import numpy as np
p=Path(__file__).parent/'data/cp064-sky-alternative';f=p/'hilly_terrain_01_puresky_1k.hdr';raw=f.read_bytes();spec=json.load(open(p/'files.json'))['hdri']['1k']['hdr'];assert len(raw)==spec['size'] and hashlib.md5(raw).hexdigest()==spec['md5']
s=io.BytesIO(raw);assert s.readline().startswith(b'#?RADIANCE')
while s.readline().strip():pass
_,hh,_,ww=s.readline().decode().split();H,W=int(hh),int(ww);assert (W,H)==(1024,512)
a=np.empty((H,W,4),np.uint8)
for y in range(H):
 v=s.read(4);assert v[:2]==b'\x02\x02' and (v[2]*256+v[3])==W
 for c in range(4):
  q=0
  while q<W:
   n=s.read(1)[0];assert n>0
   if n>128:
    n-=128;b=s.read(1)[0];a[y,q:q+n,c]=b
   else:a[y,q:q+n,c]=np.frombuffer(s.read(n),np.uint8)
   q+=n
  assert q==W
assert not s.read(1)
E=a[:,:,3].astype(np.int16);I=np.ldexp(a[:,:,:3].astype(np.float64),E[:,:,None]-136);I[E==0]=0
L=I@np.array([.2126,.7152,.0722]);theta=(np.arange(H)+.5)*np.pi/H;phi=(np.arange(W)+.5)*2*np.pi/W
D=np.stack(np.broadcast_arrays(np.sin(theta)[:,None]*np.sin(phi)[None,:],np.cos(theta)[:,None],-np.sin(theta)[:,None]*np.cos(phi)[None,:]),axis=-1)
sky=D[:,:,1]>0;where=np.unravel_index(np.argmax(np.where(sky,L,-1)),L.shape);center=D[where];dist=np.degrees(np.arccos(np.clip(D@center,-1,1)));outer=(dist>2)&(dist<5)&sky;ambient=np.median(L[outer]);bright=sky&(dist<=2)&(L>=max(ambient*15,L[where]*.05));weight=np.where(bright,np.maximum(L-ambient,0)*np.sin(theta)[:,None],0);vec=(weight[:,:,None]*D).sum((0,1));vec/=np.linalg.norm(vec);elev=float(np.degrees(np.arcsin(vec[1])));az=float(np.degrees(np.arctan2(vec[0],-vec[2]))%360);contrast=float(L[where]/max(ambient,1e-20));bright_n=int(bright.sum())
Domega=(2*np.pi/W)*(np.pi/H)*np.sin(theta)[:,None];solar_radius=2.;solar=sky&(dist<=solar_radius);Srgb=(np.where(solar[:,:,None],np.maximum(I-ambient,0),0)*Domega[:,:,None]).sum((0,1))
sky_flux=(np.where((sky&~solar)[:,:,None],I,0)*Domega[:,:,None]*np.maximum(D[:,:,1],0)[:,:,None]).sum((0,1));direct_to_diffuse=float((Srgb@np.array([.2126,.7152,.0722]))/(sky_flux@np.array([.2126,.7152,.0722])))
gate=bright_n>=2 and contrast>=50 and abs(elev-8)<=3 and direct_to_diffuse>0.3
report={'scope':'Generic source pure sky asset solar lobe compatibility: no actual Everest weather, date, scene geography, navigation or exposure calibration.','source':'https://polyhaven.com/a/hilly_terrain_01_puresky','credits':'Sergej Majboroda/Jarod Guest, CC0','bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'md5':spec['md5'],'decoded_size':[W,H],'bright_lobe_pixels':bright_n,'peak_over_local_ambient_ratio':contrast,'lobe_direction_azimuth_deg_arbitrary_source_orientation':az,'lobe_elevation_deg':elev,'frozen_target_elevation_deg':8,'elevation_tolerance_deg':3,'solar_angular_exclusion_radius_deg':solar_radius,'direct_rgb_relative_irradiance':Srgb.tolist(),'horizontal_nonsolar_RGB_relative_irradiance':sky_flux.tolist(),'direct_over_horizontal_diffuse_luma':direct_to_diffuse,'gate_pass':bool(gate)}
(p/'solar-lobe-audit.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
