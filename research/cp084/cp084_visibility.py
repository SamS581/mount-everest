import json,hashlib,numpy as np
from pathlib import Path
from PIL import Image
from scipy.ndimage import map_coordinates,distance_transform_edt,label
from osgeo import gdal
from pyproj import Transformer
p=Path('.');j=json.load(open('cp084-visibility-input.json'));prev=json.load(open('../cp082-audit/cp051-multisector-visible-audit.json'))
D=gdal.Open('cp084-native-dem.tif');H=D.ReadAsArray();A=gdal.Open('cp084-native-aux.tif').ReadAsArray();g=D.GetGeoTransform()
assert H.shape==(600,750) and A.shape==(2,600,750)
valid=(A[0]==1)&(A[1]>0)&(A[1]<=100)&np.isfinite(H)&(H>4000)&(H<9000)
e,n=np.meshgrid(g[0]+(np.arange(H.shape[1])+.5)*8,g[3]-(np.arange(H.shape[0])+.5)*8)
rects=list(prev['past_source_rectangles_excluded'])
for S in j['source_report']['selected']:
 q=S['qualification']['crop_geotransform'];rects+=[[q[0],q[3]-2400,q[0]+2400,q[3],S['tag']]]
protected=np.zeros(H.shape,bool)
for e0,n0,e1,n1,_ in rects:protected|=(e>=e0)&(e<=e1)&(n>=n0)&(n<=n1)
eligible=valid&~protected
labels,nc=label(eligible,np.array([[0,1,0],[1,1,1],[0,1,0]]))
counts=np.bincount(labels.ravel());counts[0]=0;largest=counts.argmax();region=labels==largest
assert counts[largest]==region.sum()
roi_source_quality=float(eligible.sum()/max(1,(~protected).sum()))
B=j['grid']['bounds'];s=j['lod']['step_m'];o=j['lod']['origin_px'];m=(B[2]-B[0])/1024;off=j['prior_offset'];tf=Transformer.from_crs(3857,32645,always_xy=True)
dist=distance_transform_edt(np.pad(valid,1))[1:-1,1:-1]*8;V=np.where(valid,H,0)
reports=[]
for i,Q in zip([1,5],j['camera']):
 coords=[];masks=[]
 for ax in ['x','y','z']:
  name=f'egl-cp051-peak-world-{ax}-view-{i}.png';f=p/name;b=f.read_bytes();assert hashlib.sha256(b).hexdigest()==prev['actual_coordinate_raw_sha256'][name]
  a=np.asarray(Image.open(f),dtype=np.uint32);N=(a[:,:,0]<<16)|(a[:,:,1]<<8)|a[:,:,2];coords.append(N.astype(float)/16-200000);masks.append(N>0)
 x,y,z=coords;M=masks[0];assert np.array_equal(M,masks[1]) and np.array_equal(M,masks[2]) and M.shape==(450,800)
 yaw,pitch=Q['yaw'],Q['pitch'];F=np.array([np.sin(yaw)*np.cos(pitch),np.sin(pitch),-np.cos(yaw)*np.cos(pitch)]);R=np.cross(F,[0,1,0]);R/=np.linalg.norm(R);U=np.cross(R,F);t=np.tan(np.deg2rad(25));h,w=M.shape;C=np.stack([x-Q['x'],y-Q['eye'],z-Q['z']],-1);depth=C@F;px=(C@R/(w/h*t*np.maximum(depth,.001))+1)*w/2-.5;py=(1-C@U/(t*np.maximum(depth,.001)))*h/2-.5;rr,cc=np.indices(M.shape);err=np.hypot(px-cc,py-rr);repr95=float(np.percentile(err[M&(depth>500)],95));assert repr95<.30
 E,N=tf.transform(B[0]+(x/s+o+.5)*m,B[3]-(z/s+o+.5)*m);u=(E-g[0])/8-.5;v=(N-g[3])/-8-.5
 S=map_coordinates(valid.astype(float),[v,u],order=1,mode='constant',cval=0)>.99999;Z=map_coordinates(V,[v,u],order=1,mode='constant',cval=0)+off
 P=np.zeros_like(M);clear=np.minimum.reduce([E-g[0],g[0]+H.shape[1]*8-E,N-(g[3]-H.shape[0]*8),g[3]-N])
 for e0,n0,e1,n1,_ in rects:
  P|=(E>=e0)&(E<=e1)&(N>=n0)&(N<=n1)
  clear=np.minimum(clear,np.hypot(np.maximum.reduce([e0-E,E-e1,np.zeros_like(E)]),np.maximum.reduce([n0-N,N-n1,np.zeros_like(N)])))
 residual=Z-y-5000;prior_gate=M&S&~P&(depth>500)&(depth<18000)&(abs(residual)<=140.)
 region_gate=map_coordinates(region.astype(float),[v,u],order=1,mode='constant',cval=0)>.99999
 m0=prior_gate&region_gate;m1=m0&(clear>90)&(map_coordinates(dist,[v,u],order=1,mode='constant',cval=0)>48)&(abs(residual)<=100.)
 Image.fromarray((m0*255).astype(np.uint8)).save(f'CP084-prior-{i}-qualified.png')
 R={'prior_actual_view':i,'whole_frame_pixels':int(M.size),'source_qualified_total':int(prior_gate.sum()),'largest_connected_source_region_pixels':int(m0.sum()),'conservative_interior_pixels':int(m1.sum()),'reprojection_p95_px':repr95,'relative_height_residual_quantiles_m':np.percentile(abs(residual[m0]),[25,50,90,99]).tolist() if m0.any() else [],'passes_36000':bool(m0.sum()>=36000)}
 reports.append(R);print(json.dumps(R))
out={'scope':'Prior geometry actual coordinate reprojection only, not final CP051 updated view, no real access or current conditions','source_native_cells':int(H.size),'unprotected_native_valid_cells':int(eligible.sum()),'unprotected_valid_fraction':roi_source_quality,'connected_components':int(nc),'largest_connected_native_cells':int(region.sum()),'views':reports,'passes_visibility_gate':all(v['passes_36000'] for v in reports) and roi_source_quality>=.80,'whole_crop_model_relative_consistency_not_tested':True}
Path('cp084-visibility-report.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out))
