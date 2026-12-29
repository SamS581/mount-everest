#!/usr/bin/env python3
"""Source-native central terrain and a stitched coarser outer DEM ring.
All heights are decoded Mapzen samples; no procedural displacements or route.
"""
import base64,datetime,hashlib,io,json,math
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image
from urllib.request import Request,urlopen
import prepare_terrain as old

root=Path(__file__).parent; d=root/'data';cache=d/'source-cache'
Z=12;X0=3035;Y0=1714;TILES=4;N=1024;A=256;B=768;STRIDE=4;END=1020
# Preserve CP001 local origin and scale exactly for matched cameras.
old_data=json.loads((d/'terrain.json').read_text());s=old_data['step_m']/2
origin=256+(old_data['width']-1) # global pixel index for original scene origin: 511
SUN=np.array(json.loads((d/"satellite-appearance.json").read_text())["sun_east_up_south"] if (d/"satellite-appearance.json").exists() else [.76,.69,-.42]);SUN/=np.linalg.norm(SUN)
H=np.array([SUN[0],SUN[2]]);H/=np.linalg.norm(H);TAN=SUN[1]/np.hypot(SUN[0],SUN[2])
def load(i):
 x,y=i;path=cache/f'{Z}-{x}-{y}.png';url=old.SOURCE.format(z=Z,x=x,y=y)
 if path.exists():raw=path.read_bytes()
 else:
  req=Request(url,headers={'User-Agent':'EverestExperience/0.2 (https://github.com/SamS581/mount-everest)'})
  with urlopen(req,timeout=30) as r:raw=r.read()
  path.write_bytes(raw)
 a=old.decode(raw)
 assert a.min()>1000 and a.max()<10000
 return x,y,a,dict(url=url,bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())

def b64(a):return base64.b64encode(np.ascontiguousarray(a).tobytes()).decode()
def pack(a):return dict(encoding='base64',sha256=hashlib.sha256(np.ascontiguousarray(a).tobytes()).hexdigest(),bytes=int(a.nbytes),b64=b64(a))
def interp(r,c,raster):
 i=np.clip(np.floor(c).astype(int),0,N-2);j=np.clip(np.floor(r).astype(int),0,N-2);f=np.clip(c-i,0,1);g=np.clip(r-j,0,1)
 return (raster[j,i]*(1-f)+raster[j,i+1]*f)*(1-g)+(raster[j+1,i]*(1-f)+raster[j+1,i+1]*f)*g

def horizon(r,c,a):
 # Offline source height shadow estimate on native raster: 6.5 km directional ray,
 # same light orientation as CP001.
 y=a[r,c];h=np.full(y.shape,-10,dtype=np.float32)
 for t in np.arange(1,6500/s,2):
  x=c+H[0]*t;z=r+H[1]*t;valid=(x>=0)&(x<=N-1)&(z>=0)&(z<=N-1)
  h=np.maximum(h,np.where(valid,(interp(z,x,a)-y-5)/(t*s),-10))
 return np.round(np.clip((TAN-h+.02)/.045,0,1)*255).astype(np.uint8)

def main():
 cache.mkdir(parents=True,exist_ok=True)
 a=np.zeros((N,N),dtype=np.float32);sources=[]
 seq=[(x,y) for y in range(Y0,Y0+TILES) for x in range(X0,X0+TILES)]
 with ThreadPoolExecutor(max_workers=2)as pool:
  for x,y,t,info in pool.map(load,seq):a[(y-Y0)*256:(y-Y0+1)*256,(x-X0)*256:(x-X0+1)*256]=t;sources.append(info)
 central=np.round(a[A:B+1,A:B+1]).astype('<i2');outer=np.round(a[:END+1:STRIDE,:END+1:STRIDE]).astype('<i2')
 gy,gx=np.gradient(a,s)
 # Quantized shared native normals use 2 horizontal components, reconstruct upward
 # vertical component from unit length. Identical native samples at coincident
 # outer/inner/transition vertices, thus no artificial shading discontinuity.
 norm=np.sqrt(1+gx*gx+gy*gy)
 nx=np.clip(np.round(-gx/norm*127),-127,127).astype(np.int8);nz=np.clip(np.round(-gy/norm*127),-127,127).astype(np.int8)
 r,c=np.meshgrid(np.arange(A,B+1),np.arange(A,B+1),indexing='ij');shc=horizon(r,c,a)
 r2,c2=np.meshgrid(np.arange(0,END+1,STRIDE),np.arange(0,END+1,STRIDE),indexing='ij');sho=horizon(r2,c2,a)
 # Eight-byte-like structured payload not necessary: fixed channel arrays.
 # Stitched outer cells touching inner boundary use fine vertices along that
 # edge. Each fan center is a measured source sample at the coarse midpoint.
 seams=[]
 for j in range(0,END,STRIDE):
  for i in range(0,END,STRIDE):
   if A<=j<B and A<=i<B:continue
   if ((j==A-STRIDE or j==B) and A<=i<B) or ((i==A-STRIDE or i==B) and A<=j<B):
    seams.append((j+STRIDE//2,i+STRIDE//2))
 sr,sc=np.array(seams).T
 shs=horizon(sr,sc,a)
 # pack per sample y, nx, nz, shadow as 5 bytes (little-endian signed y + bytes).
 dtype=np.dtype([('height','<i2'),('nx','i1'),('nz','i1'),('shadow','u1')])
 def encode(y,xx,zz,sh):
  result=np.empty(y.shape,dtype=dtype);result['height']=y;result['nx']=xx;result['nz']=zz;result['shadow']=sh;return pack(result)
 inner=encode(central,nx[A:B+1,A:B+1],nz[A:B+1,A:B+1],shc)
 coarse=encode(outer,nx[:END+1:STRIDE,:END+1:STRIDE],nz[:END+1:STRIDE,:END+1:STRIDE],sho)
 sc_y=np.round(a[sr,sc]).astype('<i2')
 seam=encode(sc_y,nx[sr,sc],nz[sr,sc],shs)
 # CP001 geometry must be bit-exact on retained samples; no changes to original
 # coordinate transform, sample origin, or vertical scale.
 before=np.frombuffer(base64.b64decode(old_data['heights_b64']),'<i2').reshape(256,256)
 old_diff=np.abs(before.astype(np.int32)-central[:511:2,:511:2].astype(np.int32));assert old_diff.max()==0
 # Downsampling reconstruction comparison within the original scene footprint.
 old_bilinear=np.empty((511,511),dtype=np.float32);old_bilinear[::2,::2]=before;old_bilinear[::2,1::2]=(before[:,:-1].astype(float)+before[:,1:])/2;old_bilinear[1::2,::2]=(before[:-1].astype(float)+before[1:])/2;old_bilinear[1::2,1::2]=(before[:-1,:-1].astype(float)+before[:-1,1:]+before[1:,:-1]+before[1:,1:])/4
 exact=a[A:A+511,A:A+511];e1=np.abs(old_bilinear-exact);e2=np.abs(central[:511,:511]-exact)
 P=dict(schema=2,sun_east_up_south=SUN.tolist(),step_m=s,origin_px=origin,outer_end_px=END,outer_stride=STRIDE,inner_start_px=A,inner_end_px=B,inner_N=B-A+1,outer_N=END//STRIDE+1,
   channels="5 bytes each: little-endian int16 height meters, int8 nx*127, int8 nz*127, uint8 shadow*255",inner=inner,coarse=coarse,seam=seam,seam_count=len(seams),
   source_access_date=datetime.datetime.now(datetime.timezone.utc).date().isoformat(),tiles=sources,attribution=old.ATTRIBUTION,
   full_source_samples=int(a.size),central_native_samples=int(central.size),coarse_outer_grid_samples=int(outer.size),source_range_m=[float(a.min()),float(a.max())],
   central_range_m=[int(central.min()),int(central.max())],extent_m=END*s,central_extent_m=(B-A)*s,
   retained_cp001_samples=int(before.size),retained_cp001_max_delta_m=int(old_diff.max()),cp001_sampled_grid_reconstruction_mae_m=float(e1.mean()),cp002_native_sample_rounding_mae_m=float(e2.mean()),
   source_bound="4x4 tiles, center geographic approximation unchanged, source raster original native pixels",
   limits="Source is a regional DEM, not a survey or current snow/glacier condition. Outer stride4 and seam fans vary geometry sampling resolution. Normals from native height gradients; directional shadows are inferred from 6.5km raster horizon.")
 # Split data channels for modest repository file size; each JSON chunk remains
 # directly usable by the portable builder without loading external services.
 for name in ['inner','coarse','seam']:
  (d/f'lod-{name}.json').write_text(json.dumps(P[name],separators=(',',':'))+'\n')
 report={k:v for k,v in P.items() if k not in ('inner','coarse','seam')};report['channels_sha256']={k:P[k]['sha256'] for k in ('inner','coarse','seam')}
 (d/'lod-report.json').write_text(json.dumps(report,indent=2)+'\n')
 print(json.dumps(report,indent=2))
if __name__=='__main__':main()
