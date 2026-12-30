#!/usr/bin/env /usr/bin/python3
"""Conservative source-visible generic low-east sunlight preflight.
Prior actual depth intersections, no new renderer, actual current weather,
climb route, real access, survey accuracy or source-photo lighting match."""
from pathlib import Path
import json,hashlib,base64,zipfile
import numpy as np
from scipy.ndimage import map_coordinates,distance_transform_edt
from osgeo import gdal
from pyproj import Transformer
from PIL import Image
p=Path(__file__).parent;d=p/'data';cfg=json.load(open(d/'cp063-low-sun-design.json'));lod=json.load(open(d/'lod-report.json'));src=json.load(open(d/'cp040-summit-source-audit.json'));archive=json.load(open(d/'cp051-coordinate-raw-archives.json'));gdal.UseExceptions()
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def source_grid(name,N):
 r=json.load(open(d/f'lod-{name}.json'));b=base64.b64decode(r['b64']);assert len(b)==r['bytes']==N*N*5 and hashlib.sha256(b).hexdigest()==r['sha256'];assert lod['channels_sha256'][name]==r['sha256']
 h=np.frombuffer(b,dtype=np.dtype([('h','<i2'),('nx','i1'),('nz','i1'),('shade','u1')]))['h'].reshape(N,N).astype(np.float32);return h,r['sha256']
inner,ih=source_grid('inner',lod['inner_N']);outer,oh=source_grid('coarse',lod['outer_N']);step=lod['step_m'];o=lod['origin_px'];io=lod['inner_start_px'];stride=lod['outer_stride']
def slope(h,s):a,b=np.gradient(h,s);return np.hypot(a,b)
si=slope(inner,step);so=slope(outer,step*stride)
for name in ['dem','aux']:assert sha(d/f'cp040-summit-native-{name}.tif')==src['source_crop_checksums'][name]
ds=gdal.Open(str(d/'cp040-summit-native-dem.tif'));h=ds.ReadAsArray().astype(np.float32);gt=ds.GetGeoTransform();a=gdal.Open(str(d/'cp040-summit-native-aux.tif')).ReadAsArray();ok=(a[0]==1)&(a[1]>0)&(a[1]<=100)&np.isfinite(h)&(h>4000)&(h<9000);dist=distance_transform_edt(np.pad(ok,1))[1:-1,1:-1]*8;qualified=ok&(dist>=cfg['native_source_full_margin_m']);sn=slope(h,8);b=json.load(open(d/'satellite-acquisition.json'))['grid']['bounds'];merc=(b[2]-b[0])/1024;tf=Transformer.from_crs(3857,32645,always_xy=True)
def samp(arr,v,u):return map_coordinates(arr,[v,u],order=1,mode='constant',cval=0)
def H(x,z):
 # Broad ordinary model source: actual original Mapzen product and measured
 # native central posting. Never confuse interpolation with finer source.
 px=x/step+o;pz=z/step+o;ox=px/stride;oz=pz/stride
 valid=(ox>=0)&(ox<=outer.shape[1]-1)&(oz>=0)&(oz<=outer.shape[0]-1)
 out=samp(outer,oz,ox);margin=cfg['base_occluder_above_line_m']+samp(so,oz,ox)*(step*stride*.5);code=np.where(valid,1,0)
 ix=px-io;iz=pz-io;I=(ix>=0)&(ix<=inner.shape[1]-1)&(iz>=0)&(iz<=inner.shape[0]-1)
 out[I]=samp(inner,iz[I],ix[I]);margin[I]=cfg['base_occluder_above_line_m']+samp(si,iz[I],ix[I])*step*.5;code[I]=2
 # CP040 separately dated native class1 source and original relative offset
 # only in the existing fully supported area. No use of unqualified filled cells.
 X=b[0]+(px+.5)*merc;Y=b[3]-(pz+.5)*merc
 preliminary=(abs(x-src['source_peak_model_world_xz'][0])<1600)&(abs(z-src['source_peak_model_world_xz'][1])<1600)
 k=np.flatnonzero(preliminary)
 if len(k):
  E,N=tf.transform(X[k],Y[k]);u=(E-gt[0])/8-.5;v=(N-gt[3])/-8-.5;good=samp(qualified.astype(float),v,u)>.99999;J=k[good];u=u[good];v=v[good]
  out[J]=samp(h,v,u)+src['scene_fixed_offset_m'];margin[J]=cfg['base_occluder_above_line_m']+samp(sn,v,u)*4+samp(a[1].astype(float)*.1,v,u);code[J]=3
 return out,margin,code
# Exact archive bytes. Every sampled receiver comes from actual earlier EGL
# depth coordinate image, not arbitrary terrain camera selection.
for z in archive:
 f=d/z['path'];assert sha(f)==z['sha256']
 with zipfile.ZipFile(f) as q:
  assert q.testzip() is None
  for n in z['files']:(p/n).write_bytes(q.read(n))
angles=np.radians([cfg['generic_sun_azimuth_deg_clockwise_from_north'],cfg['generic_sun_elevation_deg']])
S=np.array([np.sin(angles[0])*np.cos(angles[1]),np.sin(angles[1]),-np.cos(angles[0])*np.cos(angles[1])]);S0=np.array(cfg['prior_generic_sun_east_up_south'])
distances=np.r_[np.arange(cfg['first_ray_distance_m'],cfg['inner_ray_range_m']+1,cfg['inner_ray_step_m']),np.arange(cfg['inner_ray_range_m']+cfg['outer_ray_step_m'],cfg['maximum_horizontal_ray_m']+1,cfg['outer_ray_step_m'])]
def trace(P,S):
 # 0 unknown/unresolved; 1 known clear within broad source; 2 certain
 # occluder. If source coverage exits before 9km cap, do not call clear.
 vx,vz=S[[0,2]];hor=np.hypot(vx,vz);dx,dz=vx/hor,vz/hor;tan=S[1]/hor
 ct=np.zeros(len(P),np.uint8);last=np.zeros(len(P),bool);tmp=np.zeros(len(P));first=np.full(len(P),np.nan);active=np.ones(len(P),bool)
 for m in distances:
  ii=np.flatnonzero(active)
  if not len(ii):break
  line=P[ii,1]+m*tan;cleared=(line>cfg['clear_source_top_threshold_m'])
  if cleared.any():j=ii[cleared];ct[j]=1;active[j]=False
  jj=ii[~cleared]
  if not len(jj):continue
  hh,margin,code=H(P[jj,0]+m*dx,P[jj,2]+m*dz)
  missing=code==0;active[jj[missing]]=False
  valid=~missing;kk=jj[valid];ex=hh[valid]-(P[kk,1]+m*tan)
  occ=ex>margin[valid];confirm=occ&last[kk]
  if confirm.any():
   j=kk[confirm];ct[j]=2;first[j]=m;tmp[j]=ex[confirm];active[j]=False
  last[kk]=occ
 return ct,first,tmp
rep=[];offset=cfg['pixel_center_grid_offset'];strideP=cfg['pixel_stratification_stride'];sample=np.s_[offset::strideP,offset::strideP]
for i,vid in enumerate(cfg['actual_archived_cardinal_order'],1):
 L=[]
 for k in ['x','y','z']:
  rgb=np.asarray(Image.open(p/f'egl-cp051-peak-world-{k}-view-{i}.png').convert('RGB'),np.int32);L.append(rgb[:,:,0]*65536+rgb[:,:,1]*256+rgb[:,:,2])
 pack=np.stack(L,axis=-1);valid=(pack>0).all(2);xyz=pack.astype(float)/16-200000
 # Actual normal proxy from adjacent world-coordinate rays, reject gaps or
 # long pixel-scale jumps. Upward terrain orientation, not source surface normal.
 dl=np.roll(xyz,-1,axis=1)-np.roll(xyz,1,axis=1);dv=np.roll(xyz,-1,axis=0)-np.roll(xyz,1,axis=0);nn=np.cross(dl,dv);norm=np.linalg.norm(nn,axis=2);ng=(norm>1e-7)&(np.linalg.norm(dl,axis=2)<400)&(np.linalg.norm(dv,axis=2)<400)&valid&np.roll(valid,1,0)&np.roll(valid,-1,0)&np.roll(valid,1,1)&np.roll(valid,-1,1)
 nn=nn/np.maximum(norm[:,:,None],1e-7);nn=np.where(nn[:,:,1:2]<0,-nn,nn);potential=ng&(nn@S>cfg['direct_potential_normal_dot_min'])
 ok0=valid[sample];P=xyz[sample][ok0];P[:,1]+=5000;direct=potential[sample][ok0];height,margin,code=H(P[:,0],P[:,2]);qual=(code>0)&(abs(P[:,1]-height)<=cfg['receiver_abs_relative_source_residual_limit_m']);J=np.flatnonzero(qual);Q=P[J]
 c0,s0,h0=trace(Q,S0);c1,s1,h1=trace(Q,S)
 new=(c0==1)&(c1==2);rel=new&direct[J]
 rec=dict(archived_view=i,prior_camera_index=vid,actual_stratified_terrain_rays=int(len(P)),source_consistent_receiver_rays=int(len(J)),source_consistent_fraction=float(qual.mean()),generic_high_known_clear=int((c0==1).sum()),generic_high_definite_shadow=int((c0==2).sum()),generic_high_unknown=int((c0==0).sum()),generic_low_known_clear=int((c1==1).sum()),generic_low_definite_shadow=int((c1==2).sum()),generic_low_unknown=int((c1==0).sum()),confirmed_additional_shadow=int(new.sum()),confirmed_additional_shadow_fraction_all_actual_terrain=float(new.sum()/len(P)),confirmed_additional_shadow_and_direct_facing=int(rel.sum()),confirmed_additional_shadow_and_direct_facing_fraction_all_actual_terrain=float(rel.sum()/len(P)),confirmed_shadow_first_occluder_distance_quantiles_m=np.quantile(s1[new],[0,.5,.9,1]).tolist() if new.any() else [],confirmed_shadow_min_obstruction_m=float(h1[new].min()) if new.any() else None,actual_qualified_receiver_residual_p50_p90=np.quantile(abs(P[J,1]-height[J]),[.5,.9]).tolist())
 rep.append(rec);print(json.dumps(rec),flush=True)
 # Actual sampled point classification mask, not a new scene render.
 mask=np.zeros((*ok0.shape,3),np.uint8);idx=np.flatnonzero(ok0);flat=mask.reshape(-1,3);flat[idx]=[65,65,65];flat[idx[J]]=[92,92,92];flat[idx[J[c1==1]]]=[40,140,58];flat[idx[J[c1==2]]]=[185,100,25];flat[idx[J[new]]]=[220,63,43];flat[idx[J[rel]]]=[220,40,210];Image.fromarray(mask).save(d/f'cp063-source-visibility-mask-{i}.png')
a=[x['confirmed_additional_shadow_fraction_all_actual_terrain'] for x in rep];gate=sum(x>=.10 for x in a[:4])>=2 and max(a[2:4])>=.10 and any(min(a[j],a[k])>=.10 and abs(a[j]-a[k])<=.05 for j,k in [(0,4),(2,5)])
report={'scope':cfg['scope'],'config_SHA256':sha(d/'cp063-low-sun-design.json'),'central_source_payload_sha256':ih,'coarse_source_payload_sha256':oh,'native_source_hashes':src['source_crop_checksums'],'coordinate_archives':archive,'generic_low_sun_vector_east_up_south':S.tolist(),'gate':cfg['gate'],'gate_pass':bool(gate),'report':rep,'no_new_native_render':True,'source_visibility_only_not_exact_model':True}
(d/'cp063-low-sun-preflight.json').write_text(json.dumps(report,indent=2));print('Gate',gate)
