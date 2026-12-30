#!/usr/bin/env /usr/bin/python3
"""Physical generic 20m scan relief on the independently supported dated broad
rocky landform. Preserve exact base geometry outside modeled surface relief.
"""
from pathlib import Path
p=Path(__file__).parent;s=(p/'build_cp037_snow_skin.py').read_text()
s=s.replace('cp034-pleiades-vb.bin','cp038-mixed-vb.bin').replace('cp034-pleiades-idx.bin','cp038-mixed-idx.bin').replace('cp034-pleiades-color.bin','cp038-mixed-color.bin').replace("d/'cp034-mesh-report.json'","d/'cp038-mixed-surface-report.json'").replace("['mesh_hashes'][k]","['hashes'][k]").replace("d/'cp036-scenic-vista.json'","d/'cp038-mixed-surface-report.json'")
s=s.replace("p/f'cp037-snow-{k}.bin'","p/f'cp039-cliff-{k}.bin'").replace("d/'cp037-snow-skin-report.json').write_text","d/'cp039-cliff-geometry-report.json').write_text")
a=s.index('def height(x,z):');b=s.index('# Displacement skin',a)
s=s[:a]+'''
import base64
atlas=json.load(open(d/'cp039-cliff-mask.json'));class_data=np.frombuffer(base64.b64decode(atlas['b64']),np.uint8).reshape(atlas['height'],atlas['width'],3).astype(np.float32)/255.
assert hashlib.sha256(base64.b64decode(atlas['b64'])).hexdigest()==atlas['sha256']
rep=json.load(open(d/'cp039-source-report.json'));path=d/'cp039-cliff05-height256.u16';assert hashlib.sha256(path.read_bytes()).hexdigest()==rep['material_source']['height_derived_sha256']
H=np.fromfile(path,'<u2').reshape(256,256).astype(np.float32)/65535.
lo,hi=np.percentile(H,[2,98]);H=np.clip((H-lo)/(hi-lo),0,1);H=gaussian_filter(H,4.5,mode='wrap')
X0,Z0,X1,Z1=atlas['world_bounds']
def cliff_mask(x,z):
 u=(x-X0)/(X1-X0)*atlas['width']-.5;v=(z-Z0)/(Z1-Z0)*atlas['height']-.5
 M=[map_coordinates(class_data[:,:,j],[v,u],order=1,mode='constant' if j==0 else 'nearest',cval=0) for j in range(3)]
 return M[0],2*M[1]-1,2*M[2]-1
def blend_(U,V):
 X=U*.43+4.;Z=V*.43-6.;ix=np.floor(X).astype(np.int64);iz=np.floor(Z).astype(np.int64)
 ux=X-ix;uz=Z-iz;ux=ux*ux*(3-2*ux);uz=uz*uz*(3-2*uz)
 def hash_(a,b):
  q=(a.astype(np.uint32)*np.uint32(0x1f123bb5))^(b.astype(np.uint32)*np.uint32(0x5f356495))
  q=(q^(q>>np.uint32(15)))*np.uint32(0x2c1b3c6d)
  return (q^(q>>np.uint32(12))).astype(np.float64)/4294967295.
 return smooth(.25,.75,(1-uz)*((1-ux)*hash_(ix,iz)+ux*hash_(ix+1,iz))+uz*((1-ux)*hash_(ix,iz+1)+ux*hash_(ix+1,iz+1)))
def hmap(u,v):
 normal=map_coordinates(H,[np.mod(v,1)*256,np.mod(u,1)*256],order=1,mode='grid-wrap')
 # Match texture phase exactly: two world fixed rotated UVs plus signed hash
 # blend; no arbitrary rock placements. No geographic lithology claim.
 u2=.8*u+.6*v+.37;v2=-.6*u+.8*v+.23
 second=map_coordinates(H,[np.mod(v2,1)*256,np.mod(u2,1)*256],order=1,mode='grid-wrap')
 w=blend_(u,v);return normal*(1-w)+second*w
def height(x,z,y):
 w,nx,nz=cliff_mask(x,z);ny=np.sqrt(np.maximum(.04,1-nx*nx-nz*nz))
 W=np.stack([abs(nx),abs(ny),abs(nz)],axis=-1)**5
 W/=np.maximum(1e-6,W.sum(axis=-1,keepdims=True))
 X=x-px;Z=z-pz;Y=y-260.
 # 20m true generic scan width; geometry uses source-slope triplanar
 # projection. 0.65m normal-amplitude model, vertically compensated
 # but remains a heightfield (no overhang or shape reconstruction claim).
 dh=(W[:,0]*hmap(Z/20.,Y/20.)+W[:,1]*hmap(X/20.,Z/20.)+W[:,2]*hmap(X/20.,Y/20.)-.5)*.65/np.maximum(.55,ny)
 w=w*support(x,z)
 return (w*dh).astype(np.float32),w
'''+s[b:]
s=s.replace('<102)&mask','<259)&mask').replace('dh,w=height(v[ix,0],v[ix,2])','dh,w=height(v[ix,0],v[ix,2],baseY[ix])').replace('dh,w=height(x,z);ee=','by0=(baseY[a]+baseY[b])*.5;dh,w=height(x,z,by0);ee=')
s=s.replace('target=.16+.42*smooth(18,36,r)+1.04*smooth(36,64,r)','target=.68+.45*smooth(105,200,r)')
s=s.replace("'bounds_radius_m':83","'bounds_radius_m':240").replace("scene['virtual_motion']['samples']","scene['contact_samples']")
s=s.replace("'scope':'Modeled virtual scenic snow skin on exact native March2017 source geometry; no ground/snow survey, actual route or current conditions.'","'scope':'Modeled 20m-scale analog rock material relief on independently corroborated bare dated broad landform, base retained; no local lithology, real route or current conditions.'")
s=s.replace("'scan':'CC0 Snow02 actual 2m generic scan; broad fields 9.5m and 24m inferred scaled analogues. Amplitudes 0.14,0.36,0.56m normalized weights are modeling values, not measured thickness.'","'scan':'CC0 20m actual generic Marble Cliff05 photo scan, 0.65m inferred normal amplitude and vertical compensation bounded. Broad measured base DEM retained separately.'")
# remove reliance on Snow02 source scan at startup (no behavioral effect)
a=s.index("snowRep=json.load");b=s.index("scene=json.load",a);s=s[:a]+s[b:]
assert "height(x,z,by0)" in s and "cp039-cliff-geometry-report.json" in s
exec(compile(s,'<CP039 broad rock-face terrain skin>', 'exec'),{'__file__':str(p/'build_cp037_snow_skin.py')})
