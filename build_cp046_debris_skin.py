#!/usr/bin/env /usr/bin/python3
"""Generic true-scale scanned relief on dated original source-qualified debris;
no invented macro terrain, actual local geology, snow, access or safety."""
from pathlib import Path
import hashlib,json,numpy as np,base64
from osgeo import gdal
from pyproj import Transformer
from scipy.ndimage import map_coordinates,gaussian_filter,distance_transform_edt
from scipy.spatial import cKDTree
p=Path(__file__).parent;d=p/'data';gdal.UseExceptions()
scene=json.load(open(d/'cp045-harmonic-eye-report.json'));px,pz=scene['views'][0]['x'],scene['views'][0]['z']
B=gdal.Open(str(d/'cp045-near-dem.tif'));H=B.ReadAsArray();gt=B.GetGeoTransform();A=gdal.Open(str(d/'cp045-near-aux.tif')).ReadAsArray()
valid=(A[0]==1)&(A[1]>0)&(A[1]<=100)&np.isfinite(H)&(H>4000)&(H<9000);dist=distance_transform_edt(np.pad(valid,1))[1:-1,1:-1]*8
base=json.load(open(d/'cp045-harmonic-mesh-report.json'))
oldv=np.fromfile(p/'cp045-harmonic-vb.bin','<f4').reshape(-1,8);oldf=np.fromfile(p/'cp045-harmonic-idx.bin','<u4').reshape(-1,3);oldc=np.fromfile(p/'cp045-harmonic-color.bin',np.uint8).reshape(-1,4);oldN=len(oldv)
for k,A in [('vb',oldv),('idx',oldf),('color',oldc)]:assert hashlib.sha256(A.tobytes()).hexdigest()==base['mesh_hashes'][k]
bounds=json.load(open(d/'satellite-acquisition.json'))['grid']['bounds'];merc=(bounds[2]-bounds[0])/1024;lod=json.load(open(d/'lod-report.json'));st=lod['step_m'];o=lod['origin_px'];tf=Transformer.from_crs(3857,32645,always_xy=True)
G=json.load(open(d/'grit-material.json'));raw=base64.b64decode(G['height']['b64']);assert hashlib.sha256(raw).hexdigest()==G['height']['sha256'];H0=np.frombuffer(raw,np.uint8).reshape(256,256).astype(float)/255.
# Real 1.5m source scan, no broad rescaling; physically bounded lowpass
# before geometry sampling. Inferred amplitude 6.2cm, not measured local.
HA=gaussian_filter(H0,5.5,mode='wrap');HC=gaussian_filter(H0,13.,mode='wrap');HD=gaussian_filter(H0,30.,mode='wrap')
GEO=json.load(open(d/'glacier-context-material.json'));raw=base64.b64decode(GEO['b64']);assert hashlib.sha256(raw).hexdigest()==GEO['sha256'];Z=np.frombuffer(raw,np.uint8).reshape(GEO['height'],GEO['width'],3).astype(float)/255
def smooth(a,b,x):
 t=np.clip((x-a)/(b-a),0,1);return t*t*(3-2*t)
def source(x,z):
 r=z/st+o;c=x/st+o;X=bounds[0]+(c+.5)*merc;Y=bounds[3]-(r+.5)*merc;ee,nn=tf.transform(X,Y)
 u=(ee-gt[0])/8-.5;v=(nn-gt[3])/-8-.5
 m=map_coordinates(valid.astype(np.float32),[v,u],order=1,mode='constant',cval=0)
 D=map_coordinates(dist,[v,u],order=1,mode='constant',cval=0)
 s1=map_coordinates(Z[:,:,1],[((r-530)/240+.5)*GEO['height']-.5,((c-340)/240+.5)*GEO['width']-.5],order=1,mode='constant',cval=0)
 return smooth(8,24,D)*(m>.99999)*smooth(.5,.90,s1)
def sample(A,u,v):
 return map_coordinates(A,[np.mod(v,1)*256-.5,np.mod(u,1)*256-.5],order=1,mode='grid-wrap')
def height(x,z):
 r=np.hypot(x-px,z-pz);weight=(1-smooth(26,42,r))*source(x,z)
 # Exact CP044 global GLSL UVs; rotation matrix column-major.
 u=x/1.5;v=z/1.5;u2=.8*u+.6*v+.37;v2=-.6*u+.8*v+.23
 gx=x*.237+4.;gz=z*.211-6.;ix=np.floor(gx).astype(np.int64);iz=np.floor(gz).astype(np.int64)
 ux=gx-ix;uz=gz-iz;ux=ux*ux*(3-2*ux);uz=uz*uz*(3-2*uz)
 def hash_(a,b):
  q=(a.astype(np.uint32)*np.uint32(0x1f123bb5))^(b.astype(np.uint32)*np.uint32(0x5f356495));q=(q^(q>>np.uint32(15)))*np.uint32(0x2c1b3c6d);return (q^(q>>np.uint32(12))).astype(float)/4294967295.
 blend=smooth(.25,.75,(1-uz)*((1-ux)*hash_(ix,iz)+ux*hash_(ix+1,iz))+uz*((1-ux)*hash_(ix,iz+1)+ux*hash_(ix+1,iz+1)))
 def tex(A):return (1-blend)*sample(A,u,v)+blend*sample(A,u2,v2)
 a=smooth(14,23,r);b=smooth(26,36,r);S=(1-a)*tex(HA)+a*tex(HC);S=(1-b)*S+b*tex(HD)
 dh=.062*(S-.5)
 return (dh*weight).astype(np.float32),weight
# Exact CP037's shared-edge conforming refinement, no inferred macro terms.
s=(p/'build_cp037_snow_skin.py').read_text();a=s.index('# Displacement skin');b=s.index('# Exact horizontal interpolation',a);body=s[a:b]
body=body.replace('<102)&mask','<55)&mask').replace('.16+.42*smooth(18,36,r)+1.04*smooth(36,64,r)','.095+.15*smooth(12,23,r)+.45*smooth(24,38,r)').replace('range(8)','range(9)')
exec(compile(body,'<CP046 exact conforming static terrain skin>','exec'))
# Verify all displaced vertices truly supported by original measurements and
# geographic debris mask. Existing model broad geometry and shading preserved.
ids=np.flatnonzero(W>0);assert np.all(source(v[ids,0],v[ids,2])>0)
# Actual exact local triangle ray sample near microrelief: not real weather.
# Preserve old contact shade; only newly modeled local occlusion may darken.
tr=v[lf,:3].astype(float);cent=tr[:,:,[0,2]].mean(1);tree=cKDTree(cent);sun=np.asarray(lod['sun_east_up_south'],float);sh=np.hypot(sun[0],sun[2])
def sample_ground(points):
 out=np.zeros(len(points));ok=np.zeros(len(points),bool)
 for j in range(0,len(points),512):
  q=points[j:j+512];_,ii=tree.query(q,k=16);T=tr[ii];A=T[:,:,0,[0,2]];ab=T[:,:,1,[0,2]]-A;ac=T[:,:,2,[0,2]]-A;u=q[:,None,:]-A;det=ab[:,:,0]*ac[:,:,1]-ab[:,:,1]*ac[:,:,0];det=np.where(abs(det)<1e-12,1e-12,det)
  alpha=(u[:,:,0]*ac[:,:,1]-u[:,:,1]*ac[:,:,0])/det;beta=(ab[:,:,0]*u[:,:,1]-ab[:,:,1]*u[:,:,0])/det;hit=(alpha>=-1e-7)&(beta>=-1e-7)&(alpha+beta<=1+1e-7);h=T[:,:,0,1]+alpha*(T[:,:,1,1]-T[:,:,0,1])+beta*(T[:,:,2,1]-T[:,:,0,1]);valid=hit.any(1)
  out[j:j+len(q)]=np.sum(np.where(hit,h,0),1)/np.maximum(hit.sum(1),1);ok[j:j+len(q)]=valid
 return out,ok
P=v[ids,:3].astype(float);occluded=np.zeros(len(ids),bool);tested=0
for r in [.05,.10,.20,.40,.80]:
 h,ok=sample_ground(P[:,[0,2]]+r*sun[[0,2]]/sh);tested+=int(ok.sum());occluded|=ok&(h>P[:,1]+r*sun[1]/sh+.003)
v[ids[occluded],6]*=.12
col=np.vstack([oldc,np.zeros((len(v)-oldN,4),np.uint8)])
for k,A in [('vb',v.astype('<f4')),('idx',f.astype('<u4')),('color',col)]:A.tofile(p/f'cp046-skin-{k}.bin')
rep={'scope':'Generic 1.5m CC0 scan near material microgeometry on original qualified dated source support only; not local lithology, measured relief or current conditions/access. No macro displacement or rocks.', 'source':'Rob Tuytel / Poly Haven Rock Ground CC0, actual 1.5m physical scan width; modeled 0.062m normalized height amplitude cap, not local or measured scan absolute height', 'height_hash':G['height']['sha256'],'physical_width_m':1.5,'amplitude_cap_m':.062,'world_fixed_radius_m':42,'original_vertices':oldN,'vertex_count':len(v),'triangles':len(f),'new_vertices':len(v)-oldN,'exact_boundary_edges':len(outer),'rounds':rounds,'displaced_original_measurement_supported_vertices':len(ids),'displacement_min_m':float(np.min(v[:,1]-baseY)),'displacement_max_m':float(np.max(v[:,1]-baseY)),'displacement_abs_p95_m':float(np.percentile(np.abs(v[W>0,1]-baseY[W>0]),95)), 'actual_local_solar_sample_tests':tested,'vertices_with_confirmed_local_occlusion':int(occluded.sum()),'hashes':{k:hashlib.sha256((p/f'cp046-skin-{k}.bin').read_bytes()).hexdigest() for k in ['vb','idx','color']}}
(d/'cp046-skin-report.json').write_text(json.dumps(rep,indent=2)+'\n');print(json.dumps(rep,indent=2))
