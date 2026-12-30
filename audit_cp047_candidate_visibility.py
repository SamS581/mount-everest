#!/usr/bin/env /usr/bin/python3
"""Actual old/new same-camera source consistency at depth-tested pixels.
Each old/new point evaluated at its own intersection; no independent survey."""
from pathlib import Path
import json,hashlib,numpy as np
from PIL import Image
from osgeo import gdal
from pyproj import Transformer
from scipy.ndimage import distance_transform_edt,map_coordinates
p=Path(__file__).parent;d=p/'data';gdal.UseExceptions()
q=json.load(open(d/'cp047-visible-source-audit.json'));B=json.load(open(d/'satellite-acquisition.json'))['grid']['bounds'];L=json.load(open(d/'lod-report.json'));s=L['step_m'];o=L['origin_px'];m=(B[2]-B[0])/1024;tf=Transformer.from_crs(3857,32645,always_xy=True)
D=gdal.Open(str(d/'cp047-turned-dem.tif'));H=D.ReadAsArray();A=gdal.Open(str(d/'cp047-turned-aux.tif')).ReadAsArray();g=D.GetGeoTransform();valid=(A[0]==1)&(A[1]>0)&(A[1]<=100)&np.isfinite(H)&(H>4000)&(H<9000);dist=distance_transform_edt(np.pad(valid,1))[1:-1,1:-1]*8;h=np.where(valid,H,0.);off=json.load(open(d/'cp047-turned-source-report.json'))['scene_fixed_offset_m']
def decode(f):
 A=np.asarray(Image.open(f),dtype=np.uint32);N=(A[:,:,0]<<16)|(A[:,:,1]<<8)|A[:,:,2];return N.astype(float)/16-200000,N>0
out=[];hashes={}
for tag,i in [('world',4),('candidate-world',1)]:
 L=[];M=[]
 for a in ['x','y','z']:
  f=p/f'egl-cp047-{tag}-{a}-view-{i}.png';hashes[f.name]=hashlib.sha256(f.read_bytes()).hexdigest();v,k=decode(f);L.append(v);M.append(k)
 x,y,z=L;assert np.array_equal(M[0],M[1]) and np.array_equal(M[0],M[2]);M=M[0];E,N=tf.transform(B[0]+(x/s+o+.5)*m,B[3]-(z/s+o+.5)*m)
 u=(E-g[0])/8-.5;v=(N-g[3])/-8-.5;M0=map_coordinates(valid.astype(float),[v,u],order=1,mode='constant',cval=0)>.99999;source=map_coordinates(h,[v,u],order=1,mode='constant',cval=0)+off;fade=map_coordinates(dist,[v,u],order=1,mode='constant',cval=0)
 clear=np.minimum.reduce([E-g[0],g[0]+H.shape[1]*8-E,N-(g[3]-H.shape[0]*8),g[3]-N])
 for e0,n0,e1,n1,_ in q['past_source_rectangles_excluded']:
  clear=np.minimum(clear,np.hypot(np.maximum.reduce([e0-E,E-e1,np.zeros_like(E)]),np.maximum.reduce([n0-N,N-n1,np.zeros_like(N)])))
 qual=M&M0&(clear>90)&(fade>48)
 out.append({'qual':qual,'residual':np.abs(source-y-5000)})
common=out[0]['qual']&out[1]['qual'];assert common.sum()>2000
r={'scope':'Actual old/new ray intersections evaluated against same relative registered fitting source at each own surface point. Common full-weight interior pixel mask, NOT independent accuracy or physically identical intersection; no real conditions/current/access claim.','common_interior_pixels':int(common.sum()),'individual_full_weight_interior_pixels':[int(x['qual'].sum()) for x in out],'old_mean_abs_relative_fit_m':float(out[0]['residual'][common].mean()),'new_mean_abs_relative_fit_m':float(out[1]['residual'][common].mean()),'old_abs_quantiles_m':np.percentile(out[0]['residual'][common],[50,90,99]).tolist(),'new_abs_quantiles_m':np.percentile(out[1]['residual'][common],[50,90,99]).tolist(),'raw_coordinate_sha256':hashes}
(d/'cp047-actual-source-fit-report.json').write_text(json.dumps(r,indent=2)+'\n');Image.fromarray(common.astype(np.uint8)*255).save(p/'proof/CP047-common-source-interior-mask.png');print(r)
