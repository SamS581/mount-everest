#!/usr/bin/env /usr/bin/python3
"""Actual old/new respective ray intersections against same fitting source in
three independent sectors. Not survey ground truth."""
from pathlib import Path
import json,hashlib,numpy as np
from PIL import Image
from osgeo import gdal
from scipy.ndimage import distance_transform_edt,map_coordinates
from pyproj import Transformer
p=Path(__file__).parent;d=p/'data';gdal.UseExceptions();q=json.load(open(d/'cp051-multisector-visible-audit.json'));S=json.load(open(d/'cp051-multisector-source-report.json'))
B=json.load(open(d/'satellite-acquisition.json'))['grid']['bounds'];L=json.load(open(d/'lod-report.json'));s=L['step_m'];o=L['origin_px'];m=(B[2]-B[0])/1024;tf=Transformer.from_crs(3857,32645,always_xy=True)
def decode(f):
 A=np.asarray(Image.open(f),dtype=np.uint32);N=(A[:,:,0]<<16)|(A[:,:,1]<<8)|A[:,:,2];return N.astype(float)/16-200000,N>0
hashes={};reports=[]
for select in S['selected']:
 i=select['sector'];tag=select['tag'];D=gdal.Open(str(d/f'cp051-{tag}-dem.tif'));H=D.ReadAsArray();A=gdal.Open(str(d/f'cp051-{tag}-aux.tif')).ReadAsArray();g=D.GetGeoTransform();valid=(A[0]==1)&(A[1]>0)&(A[1]<=100)&np.isfinite(H)&(H>4000)&(H<9000);dist=distance_transform_edt(np.pad(valid,1))[1:-1,1:-1]*8;h=np.where(valid,H,0.);off=select['qualification']['scene_fixed_offset_m'];out=[]
 for kind in ['peak-world','candidate-world']:
  L=[];M=[]
  for a in ['x','y','z']:
   f=p/f'egl-cp051-{kind}-{a}-view-{i}.png';hashes[f.name]=hashlib.sha256(f.read_bytes()).hexdigest();v,k=decode(f);L.append(v);M.append(k)
  x,y,z=L;assert np.array_equal(M[0],M[1]) and np.array_equal(M[0],M[2]);M=M[0];E,N=tf.transform(B[0]+(x/s+o+.5)*m,B[3]-(z/s+o+.5)*m)
  u=(E-g[0])/8-.5;v=(N-g[3])/-8-.5;M0=map_coordinates(valid.astype(float),[v,u],order=1,mode='constant',cval=0)>.99999;source=map_coordinates(h,[v,u],order=1,mode='constant',cval=0)+off;fade=map_coordinates(dist,[v,u],order=1,mode='constant',cval=0)
  clear=np.minimum.reduce([E-g[0],g[0]+H.shape[1]*8-E,N-(g[3]-H.shape[0]*8),g[3]-N])
  for e0,n0,e1,n1,_ in q['past_source_rectangles_excluded']:clear=np.minimum(clear,np.hypot(np.maximum.reduce([e0-E,E-e1,np.zeros_like(E)]),np.maximum.reduce([n0-N,N-n1,np.zeros_like(N)])))
  qual=M&M0&(clear>90)&(fade>48)&(abs(source-y-5000)<=100.)
  out.append({'qual':qual,'residual':abs(source-y-5000)})
 common=out[0]['qual']&out[1]['qual'];assert common.sum()>200
 r={'source':tag,'cardinal_view':i,'common_interior_pixels':int(common.sum()),'individual_full_weight_interior_pixels':[int(x['qual'].sum()) for x in out],'old_mean_abs_relative_fit_m':float(out[0]['residual'][common].mean()),'new_mean_abs_relative_fit_m':float(out[1]['residual'][common].mean()),'old_abs_quantiles_m':np.percentile(out[0]['residual'][common],[50,90,99]).tolist(),'new_abs_quantiles_m':np.percentile(out[1]['residual'][common],[50,90,99]).tolist()}
 reports.append(r);Image.fromarray(common.astype(np.uint8)*255).save(p/f'proof/CP051-common-source-sector{i}-mask.png')
(d/'cp051-actual-source-fit-report.json').write_text(json.dumps({'scope':'Actual depth-tested old/new respective intersection consistency with original same fitting source under common fully supported pixel mask. Not independent absolute or photographic accuracy.','sectors':reports,'raw_coordinate_sha256':hashes},indent=2)+'\n');print(json.dumps(reports,indent=2))
