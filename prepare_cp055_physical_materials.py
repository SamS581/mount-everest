#!/usr/bin/env /usr/bin/python3
"""Actual generic CC0 source maps, world-scale materials, oriented HDR for
bounded Cycles proof. No real Everest photograph/weather or local material survey."""
from pathlib import Path
import json,hashlib,base64,math
import numpy as np
from PIL import Image
from scipy.ndimage import map_coordinates
from osgeo import gdal
p=Path(__file__).parent;d=p/'data';out=d/'cp055-assets'
def sha(f):return hashlib.file_digest(open(f,'rb'),'sha256').hexdigest()
for q in json.load(open(d/'cp055-source-acquisition.json'))['sources']:assert sha(out/q['name'])==q['sha256']
# Reuse exact previously validated Radiance decoder only.
src=(p/'prepare_cp022_sky.py').read_text();a=src.index('def read_hdr');b=src.index('def unit',a);exec(src[a:b],globals())
gdal.UseExceptions();h=gdal.Open(str(out/'snow-height.png')).GetRasterBand(1).ReadAsArray() if False else None
ds=gdal.Open(str(out/'snow-height.png'));h=ds.GetRasterBand(1).ReadAsArray();assert h.shape==(1024,1024) and h.dtype==np.uint16
Image.fromarray(h).save(out/'snow-height16.png')
assert np.array_equal(gdal.Open(str(out/'snow-height16.png')).ReadAsArray(),h)
def raw(obj):
 b=base64.b64decode(obj['b64']);assert hashlib.sha256(b).hexdigest()==obj['sha256']
 return np.frombuffer(b,np.uint8).reshape(obj['height'],obj['width'],-1)
grit=json.load(open(d/'grit-material.json'));color=raw(grit['color']);NR=raw(grit['normal']);aux=raw(grit['aux']);Image.fromarray(color).save(out/'grit-color.png');Image.fromarray(NR[:,:,2]).save(out/'grit-rough.png');Image.fromarray(aux[:,:,1]).save(out/'grit-height.png')
cliff=raw(json.load(open(d/'cliff-material.json')));Image.fromarray(cliff[:,:,0]).save(out/'cliff-luma.png')
# Blender v4.3.2 direction_to_equirectangular: u=(pi-atan2(y,x))/(2pi),
# v=1-acos(z)/pi; EXR/HDR rows top to bottom are v=1->0.
# Scene native azim clockwise from north; phi=pi/2-az -> u=.25+az/(2pi).
S=json.load(open(d/'cp022-sky-hdr.json'))['normal'];A=read_hdr(out/'generic-sky-source.hdr');H,W=A.shape[:2]
az=(np.arange(W)+.5)/W*2*np.pi-np.pi/2;el=(.5-(np.arange(H)+.5)/H)*np.pi
AZ,EL=np.meshgrid(az,el);sa=np.deg2rad(S['source_sun_azimuth_deg']);se=np.deg2rad(S['source_sun_elevation_deg']);ta=np.deg2rad(S['target_sun_azimuth_deg']);te=np.deg2rad(S['existing_target_sun_elevation_deg'])
AA=((AZ-ta+sa+np.pi)%(2*np.pi))-np.pi
EE=np.where(EL<=0,EL,np.where(EL<=te,EL*se/te,se+(EL-te)*(np.pi/2-se)/(np.pi/2-te)))
xx=(AA+np.pi)/(2*np.pi)*W-.5;yy=(.5-EE/np.pi)*H-.5;wrap=np.concatenate([A[:,-1:],A,A[:,:1]],axis=1)
# Relative radiance scale pi*prior normalized source: diffuse response /pi
# preserves prior broad irradiance scale without claiming absolute radiometry.
sky=np.stack([map_coordinates(wrap[:,:,k],[yy,xx+1],order=1,mode='nearest') for k in range(3)],axis=-1)*float(S['source_normalization'])*np.pi
cosang=np.sin(EL)*np.sin(te)+np.cos(EL)*np.cos(te)*np.cos(AZ-ta)
cap=(cosang>np.cos(np.deg2rad(2.5)))&(EL>0)
ring=(cosang>np.cos(np.deg2rad(4.)))&~cap&(EL>0)
diff=sky.copy();diff[cap]=np.median(sky[ring],axis=0)
# Camera sees actual generic sky with sun; illumination uses diffuse map and
# explicit source-integrated directional Sun, avoiding double illumination.
def write_rgbe(path,img):
 M=np.max(img,axis=-1);_,exp=np.frexp(M);scale=np.exp2(8-exp.astype(np.float32));rgb=np.clip(img*scale[:,:,None],0,255).astype(np.uint8);ex=np.clip(exp+128,0,255).astype(np.uint8);ex[M<1e-32]=0;rgb[M<1e-32]=0;A=np.dstack([rgb,ex])
 with open(path,'wb') as f:
  f.write(f"#?RADIANCE\nFORMAT=32-bit_rle_rgbe\n\n-Y {H} +X {W}\n".encode())
  for row in A:
   f.write(bytes((2,2,W>>8,W&255)))
   for k in range(4):
    for start in range(0,W,128):
     b=bytes(row[start:start+128,k]);f.write(bytes((len(b),)));f.write(b)
write_rgbe(out/'sky-camera-oriented.hdr',sky);write_rgbe(out/'sky-light-diffuse.hdr',diff)
read=read_hdr(out/'sky-light-diffuse.hdr');err=float(abs(read-diff).mean());assert read.shape==diff.shape
omega=(2*np.pi/W)*(np.pi/H)*np.cos(EL);E=np.sum(read*np.maximum(np.sin(EL),0)[...,None]*omega[...,None],axis=(0,1))
target=np.asarray(S['diffuse_axes'][2])*np.pi
solar=np.array(S['solar_rgb'])*np.pi
# Verified generic source-integrated solar disk mapped to directional light.
rep=dict(scope='Generic CC0 source radiance reoriented to previous illustrative sun, no historical/local weather. Camera sees full generic HDR; lighting uses sun-removed diffuse map plus explicit source-integrated solar light, no double counted sun. Relative scale, not absolute radiometry. CC0 generic scans at physical widths, bump amplitudes inferred.',camera_sky_sha256=sha(out/'sky-camera-oriented.hdr'),lighting_sky_sha256=sha(out/'sky-light-diffuse.hdr'),target_sun_azimuth_deg=S['target_sun_azimuth_deg'],target_sun_elevation_deg=S['existing_target_sun_elevation_deg'],source_diffuse_horizontal_integral=E.tolist(),prior_target_diffuse_horizontal_integral=target.tolist(),relative_integral_mae=float(abs(E-target).mean()/target.mean()),radiance_rgbe_readback_MAE=err,directional_solar_rgb=solar.tolist(),generic_sun_angular_diameter_rad=.0093,material_assets={k:sha(out/k) for k in ['snow-height16.png','snow-diffuse.jpg','grit-color.png','grit-rough.png','grit-height.png','cliff-luma.png']},source_scan_width_m={'snow':2,'grit':1.5,'cliff':8.1},inferred_bump_distance_m={'snow':.018,'grit':.040},mapping_reference='https://raw.githubusercontent.com/blender/blender/v4.3.2/intern/cycles/kernel/camera/projection.h')
(d/'cp055-physical-material-report.json').write_text(json.dumps(rep,indent=2));print(json.dumps(rep,indent=2))
