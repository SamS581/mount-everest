#!/usr/bin/env python3
"""Prepare compact source-shape LODs and actual diffuse/AO vertex samples.
Generic CC0 Poly Haven scans, not surveyed local geology or footholds."""
import json,hashlib,base64
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
from scipy.ndimage import map_coordinates
from PIL import Image
root=Path(__file__).parent;d=root/'data';cache=d/'rock-scan-cache'
meta=json.loads((d/'cp019-rock-scan-acquisition.json').read_text())
def pack(a):
 a=np.ascontiguousarray(a);raw=a.tobytes();return {'count':int(a.size),'sha256':hashlib.sha256(raw).hexdigest(),'b64':base64.b64encode(raw).decode()}
def accessor(q,raw,i):
 a=q['accessors'][i];v=q['bufferViews'][a['bufferView']];dims={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']];typ={5126:'<f4',5123:'<u2',5125:'<u4',5121:'u1'}[a['componentType']];offset=v.get('byteOffset',0)+a.get('byteOffset',0);dt=np.dtype(typ);stride=v.get('byteStride',dt.itemsize*dims)
 return np.ndarray((a['count'],dims),dtype=dt,buffer=raw,offset=offset,strides=(stride,dt.itemsize)).copy()
def norm(v):return v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-9)
def linear(a):return np.where(a<=.04045,a/12.92,((a+.055)/1.055)**2.4)
def texture(q,folder,uri,uv):
 a=np.asarray(Image.open(folder/uri).convert('RGB'),np.float32)/255.;h,w=a.shape[:2];x=np.clip(uv[:,0],0,1)*(w-1);y=np.clip(uv[:,1],0,1)*(h-1)
 return np.stack([map_coordinates(a[:,:,k],[y,x],order=1,mode='nearest')for k in range(3)],-1)
result={'license':'CC0 1.0 Universal','scope':'Generic photographed rock shape and diffuse/AO samples; vertex-cluster simplification and scaled/rotated local scene placement inferred, not site scan.'};report={}
for name in ['rock_07','rock_09','stone_01']:
 folder=cache/name;fi=meta[name]['files'];q=json.loads((folder/f'{name}_1k.gltf').read_text());r=(folder/q['buffers'][0]['uri']).read_bytes()
 for k,desc in fi.items():assert hashlib.sha256((folder/k).read_bytes()).hexdigest()==desc['sha256']
 # Published glTF is a single mesh/node; no ignored source transform.
 assert len(q['meshes'])==len(q['nodes'])==1 and not any(k in q['nodes'][0] for k in ('matrix','translation','rotation','scale'))
 p=q['meshes'][0]['primitives'][0];attrs=p['attributes'];pos=accessor(q,r,attrs['POSITION']).astype(float);normal=norm(accessor(q,r,attrs['NORMAL']).astype(float));uv=accessor(q,r,attrs['TEXCOORD_0']);tris=accessor(q,r,p['indices']).reshape(-1,3).astype(np.int64)
 mat=q['materials'][p['material']];tx=q['textures'];imgs=q['images'];diff=imgs[tx[mat['pbrMetallicRoughness']['baseColorTexture']['index']]['source']]['uri'];arm=imgs[tx[mat['pbrMetallicRoughness']['metallicRoughnessTexture']['index']]['source']]['uri']
 rgb=linear(texture(q,folder,diff,uv));AO=texture(q,folder,arm,uv)[:,0]
 if 'COLOR_0'in attrs:
  co=accessor(q,r,attrs['COLOR_0']);rgb*=co[:,:3]
 bmin=pos.min(0);bmax=pos.max(0);center=(bmin+bmax)/2;pos[:,0]-=center[0];pos[:,2]-=center[2];pos[:,1]-=bmin[1]
 radius=np.max(np.linalg.norm(pos[:,[0,2]],axis=1));pos/=radius
 result[name]={'source':meta[name]['source'],'authors':meta[name]['authors'],'source_extent_gltf_units':(bmax-bmin).tolist(),'source_normalized_height':float(pos[:,1].max()),'lods':{}}
 report[name]={'source_vertices':len(pos),'source_triangles':len(tris),'source_extent_gltf_units':(bmax-bmin).tolist(),'source_normalized_radius':1.,'source_minmax_linear_RGB':[[float(x)for x in rgb.min(0)],[float(x)for x in rgb.max(0)]],'lods':{}}
 for label,cell in [('fine',.065),('medium',.115),('coarse',.20)]:
  key=np.floor(pos/cell).astype(np.int32);_,inverse=np.unique(key,axis=0,return_inverse=True);nc=int(inverse.max())+1;count=np.bincount(inverse)
  def avg(a):return np.stack([np.bincount(inverse,weights=a[:,k])/count for k in range(a.shape[1])],-1)
  v=avg(pos);n=norm(avg(normal));co=avg(np.column_stack([rgb,AO]))
  # Preserve the actual scan's global base and radius, all positions remain
  # convex combinations of source vertices, no authored rock ring.
  v[:,1]-=v[:,1].min();f=inverse[tris];ok=(f[:,0]!=f[:,1])&(f[:,0]!=f[:,2])&(f[:,1]!=f[:,2]);f=f[ok]
  _,inds=np.unique(np.sort(f,axis=1),axis=0,return_index=True);f=f[np.sort(inds)]
  ar=np.linalg.norm(np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]),axis=1);f=f[ar>1e-7]
  # Coarse clustering relocation distances, compared to original scan points.
  err=np.linalg.norm(v[inverse]-pos,axis=1)
  # Preserve artistic generic scanned color, ensure sentinel alpha marks scan.
  co=np.round(np.clip(co,0,1)*255).astype(np.uint8);co[:,3]=np.maximum(co[:,3],1)
  assert len(v)<65536 and len(f)>30
  data={'vertices':len(v),'triangles':len(f),'height':float(v[:,1].max()),'position':pack(v.astype('<f4')),'normal':pack(n.astype('<f4')),'color_ao':pack(co),'indices':pack(f.astype('<u2'))}
  result[name]['lods'][label]=data
  report[name]['lods'][label]={'vertices':len(v),'triangles':len(f),'cell_normalized_radius':cell,'mean_relocation_radius':float(err.mean()),'p95_relocation_radius':float(np.percentile(err,95)),'max_relocation_radius':float(err.max()),'height_normalized_radius':float(v[:,1].max())}
(d/'moraine-rock-scans.json').write_text(json.dumps(result,separators=(',',':'))+'\n');(d/'moraine-rock-scans-report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
