#!/usr/bin/env python3
"""Separate historical scenic-study terrain, not a modern map or ascent route.
Uses checksum-verified Owen King CC BY 4.0 1984 photographic DEM (Zenodo v2).
The current selected viewer is untouched. All geometry, including outer
transition, is world-fixed, measured historic interior and modern context.
"""
import base64,hashlib,json,math,sys
from pathlib import Path
import numpy as np
from scipy.ndimage import map_coordinates, distance_transform_edt,gaussian_filter
from osgeo import gdal
root=Path(__file__).parent;d=root/'data';gdal.UseExceptions()
def j(s):return json.loads((d/(s+'.json')).read_text())
def decoded(q,h,w,unsigned=False):
 raw=base64.b64decode(q['b64']);a=np.frombuffer(raw,np.uint8).reshape(h,w,5)
 return np.ascontiguousarray(a[:,:,:2]).view('<u2' if unsigned else '<i2').reshape(h,w).astype(np.float32)
lod=j('lod-report');s=lod['step_m'];o=lod['origin_px'];coarse=decoded(j('lod-coarse'),256,256);inner=decoded(j('lod-inner'),513,513)
west=j('west-vista-terrain');wh=decoded(west,west['height'],west['width'])
patches=[]
for name in ('mountain-dem','nuptse-dem','glacier-dem'):
 q=j(name);h=decoded(q,q['height'],q['width'],True)*q['height_scale']+q['height_offset'];patches.append((q,h))
def current(r,c):
 a=map_coordinates(coarse,[r/4,c/4],order=1,mode='nearest')
 a=np.where((r>=256)&(r<=768)&(c>=256)&(c<=768),map_coordinates(inner,[r-256,c-256],order=1,mode='nearest'),a)
 a=np.where((r>=west['R0'])&(r<=west['R1'])&(c>=west['C0'])&(c<=west['C1']),map_coordinates(wh,[r-west['R0'],c-west['C0']],order=1,mode='nearest'),a)
 for q,h in patches:
  a=np.where((r>=q['R0'])&(r<=q['R1'])&(c>=q['C0'])&(c<=q['C1']),map_coordinates(h,[(r-q['R0'])*q['sub'],(c-q['C0'])*q['sub']],order=1,mode='nearest'),a)
 return a
# Build exact shared-boundary scenic meshes: historic fine and source-decimated,
# plus current geographic comparator. Current browser runtime is untouched.
asset=j('historic-terrain-study');R0,R1,C0,C1=[asset[k] for k in ('R0','R1','C0','C1')]
grid=np.frombuffer(base64.b64decode(asset['b64']),'<i2').reshape(asset['height'],asset['width']).astype(np.float32)*asset['height_scale_m']+asset['height_offset_m']
assert hashlib.sha256(base64.b64decode(asset['b64'])).hexdigest()==asset['sha256']
mode=sys.argv[1] if len(sys.argv)>1 else 'fine';assert mode in ('fine','decimated','current')
sub=8 if mode=='fine' else 1
rr=np.arange(R0,R1+1/sub,1/sub,dtype=np.float32);cc=np.arange(C0,C1+1/sub,1/sub,dtype=np.float32);C,R=np.meshgrid(cc,rr);H,W=R.shape
Y=grid[::8//sub,::8//sub] if mode!='current' else current(R,C)
Y=np.ascontiguousarray(Y)
# Continuous source surface gradients, source terrain direct shadow.
gy,gx=np.gradient(Y,s/sub);L=np.sqrt(1+gx*gx+gy*gy);nx,ny,nz=-gx/L,1/L,-gy/L
sun=np.array(lod['sun_east_up_south']);Hsun=sun[[0,2]]/np.linalg.norm(sun[[0,2]]);tan=sun[1]/np.linalg.norm(sun[[0,2]])
horizon=np.full(Y.shape,-1,dtype=np.float32)
for t in np.geomspace(s/sub,9000,50):
 r=R+Hsun[1]*t/s;c=C+Hsun[0]*t/s
 valid=(r>=R0)&(r<=R1)&(c>=C0)&(c<=C1)
 a=map_coordinates(Y,[(r-R0)*sub,(c-C0)*sub],order=1,mode='nearest')
 # Outside historic region use broad actual current packed terrain.
 a=np.where(valid,a,map_coordinates(coarse,[r/4,c/4],order=1,mode='nearest'))
 horizon=np.maximum(horizon,(a-Y-1.5)/t)
shade=np.clip((tan-horizon+.025)/.05,0,1)
vb=np.stack([(C-o)*s,Y-5000,(R-o)*s,nx,ny,nz,shade,np.zeros_like(Y)],-1).reshape(-1,8).astype('<f4')
# Outer broad source with same historic boundary IDs. Perimeter fans insert
# all central fine vertices, preventing T-junctions and holes.
outer=np.arange(0,1021,4,dtype=np.float32);PC,PR=np.meshgrid(outer,outer);PY=current(PR,PC);dy,dx=np.gradient(PY,s*4);LL=np.sqrt(dx*dx+dy*dy+1)
ov=np.stack([(PC-o)*s,PY-5000,(PR-o)*s,-dx/LL,1/LL,-dy/LL,np.ones_like(PY),np.zeros_like(PY)],-1).reshape(-1,8).astype('<f4')
def inside(r,c):return R0<=r<=R1 and C0<=c<=C1
def innerid(r,c):return int(round((r-R0)*sub))*W+int(round((c-C0)*sub))
ids=np.empty((256,256),dtype=np.int64);add=[]
for ri,r in enumerate(range(0,1021,4)):
 for ci,c in enumerate(range(0,1021,4)):
  if inside(r,c):ids[ri,ci]=innerid(r,c)
  else:ids[ri,ci]=len(vb)+len(add);add.append(ov[ri*256+ci])
baseN=len(vb);I=np.arange((H-1)*W,dtype=np.int64).reshape(H-1,W)[:,:-1].ravel()
faces=np.stack([I,I+W,I+1,I+1,I+W,I+W+1],-1).reshape(-1,3)
extra=[];fans=0;seamEdges=0
def outid(r,c):return int(ids[r//4,c//4])
for r in range(0,1020,4):
 for c in range(0,1020,4):
  if R0<=r<R1 and C0<=c<C1:continue
  corners=[(r,c),(r+4,c),(r+4,c+4),(r,c+4)]
  poly=[];split=False
  for k,a in enumerate(corners):
   b=corners[(k+1)%4];poly.append(outid(*a))
   if inside(*a) and inside(*b):
    split=True;seamEdges+=4*sub
    for l in range(1,4*sub):poly.append(innerid(a[0]+(b[0]-a[0])*l/(4*sub),a[1]+(b[1]-a[1])*l/(4*sub)))
  if split:
   r2=r+2.;c2=c+2.;z=current(np.array([r2]),np.array([c2]))[0];qid=baseN+len(add)
   add.append(np.array([(c2-o)*s,z-5000,(r2-o)*s,0,1,0,1,0],dtype='<f4'))
   extra.extend((qid,poly[k],poly[(k+1)%len(poly)]) for k in range(len(poly)));fans+=1
  else:extra.extend(((poly[0],poly[1],poly[3]),(poly[3],poly[1],poly[2])))
vb=np.concatenate([vb,np.array(add,dtype='<f4')]);tri=np.concatenate([faces,np.array(extra,dtype=np.int64)]).astype('<u4')
assert np.isfinite(vb).all() and tri.max()<len(vb)
# Independently verify all shared boundary edges occur exactly twice, among
# both central and outer patch faces, with no duplicate points at seams.
boundary=set()
for row,col,dr,dc,n in [(0,0,0,1,W-1),(H-1,0,0,1,W-1),(0,0,1,0,H-1),(0,W-1,1,0,H-1)]:
 for k in range(n):
  a=(row+k*dr)*W+col+k*dc;b=(row+(k+1)*dr)*W+col+(k+1)*dc;boundary.add((min(a,b),max(a,b)))
from collections import Counter
counts=Counter()
for tt in (faces,np.array(extra,dtype=np.int64)):
 for i in range(3):
  a=tt[:,i];b=tt[:,(i+1)%3];sel=(a<baseN)&(b<baseN)
  # only edges both on rectangular central perimeter
  aa=a[sel];bb=b[sel];ar,ac=aa//W,aa%W;br,bc=bb//W,bb%W
  z=((ar==0)&(br==0))|((ar==H-1)&(br==H-1))|((ac==0)&(bc==0))|((ac==W-1)&(bc==W-1))
  counts.update((int(min(x,y)),int(max(x,y))) for x,y in zip(aa[z],bb[z]))
assert all(counts[q]==2 for q in boundary) and len(boundary)==seamEdges
# Actual sampled triangle height at viewpoint and +2m translated eye.
def height(r,c):
 u=(c-C0)*sub;v=(r-R0)*sub;i=int(np.floor(u));j=int(np.floor(v));f=u-i;g=v-j
 a,b,cc,dd=Y[j,i],Y[j,i+1],Y[j+1,i],Y[j+1,i+1]
 return a+(b-a)*f+(cc-a)*g if f+g<=1 else dd+(cc-dd)*(1-f)+(b-dd)*(1-g)
r,c=asset['camera_grid'];views=[]
for yaw,pitch in [(0.52,.15),(1.4,.10)]:
 for delta in (0,2):
  cr=c+delta/s;views.append({'x':(cr-o)*s,'z':(r-o)*s,'eye':float(height(r,cr)-5000+1.65),'yaw':yaw,'pitch':pitch,'vfov':55,'roll':0,'translated_m':delta})
cam=json.loads((root/'egl-camera.json').read_text());cam['historic']=views
(root/f'cp016-{mode}-camera.json').write_text(json.dumps(cam))
vb.tofile(root/f'cp016-{mode}-vb.bin');tri.tofile(root/f'cp016-{mode}-idx.bin')
report={'mode':mode,'vertex_count':len(vb),'triangles':len(tri),'shared_boundary_edges':len(boundary),'shared_boundary_edges_correct':len(boundary),'outer_fan_cells':fans,'mesh_spacing_m':s/sub,'geometry_sha256':hashlib.sha256(vb.tobytes()+tri.tobytes()).hexdigest(),'camera_height_m':1.65,'scope':'Separate historical visual proof only. Mixed dated source, no actual accessible site or route.'}
(root/f'cp016-{mode}-mesh-report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))
