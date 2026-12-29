#!/usr/bin/env python3
"""Actual geometry and source/appearance validation; no real access claim."""
from pathlib import Path
import json,hashlib,base64
import numpy as np
from PIL import Image,ImageDraw
from osgeo import gdal
p=Path(__file__).parent;r=json.loads((p/'data/cp024-shore-report.json').read_text());c=json.loads((p/'data/cp024-camera-screen.json').read_text());prior=json.loads((p/'data/cp021-lake-mesh-report.json').read_text());source=json.loads((p/'data/cp021-pond-footprint.json').read_text())
old=np.fromfile(p/'lake-vb.bin','<f4').reshape(-1,8);oldf=np.fromfile(p/'lake-idx.bin','<u4').reshape(-1,3);v=np.fromfile(p/'cp024-shore-vb.bin','<f4').reshape(-1,8);f=np.fromfile(p/'cp024-shore-idx.bin','<u4').reshape(-1,3)
assert np.array_equal(old,v[:len(old)]);assert np.array_equal(oldf[-r['unchanged_water_triangle_count']:],f[-r['unchanged_water_triangle_count']:])
widx=np.unique(oldf[-r['unchanged_water_triangle_count']:]);assert np.array_equal(v[widx],old[widx])
x0,z0,x1,z1=r['ground_bounds'];g=oldf[:-r['unchanged_water_triangle_count']];inside=(old[:,0]>=x0-.03)&(old[:,0]<=x1+.03)&(old[:,2]>=z0-.03)&(old[:,2]<=z1+.03)&(old[:,7]<.001)
keep=~inside[g].all(axis=1);assert (~keep).sum()==r['original_source_patch_triangles_replaced'];assert np.array_equal(g[keep],f[:keep.sum()])
m=f[keep.sum():keep.sum()+r['refined_ground_triangles']];A=v[m[:,1]][:,[0,2]]-v[m[:,0]][:,[0,2]];B=v[m[:,2]][:,[0,2]]-v[m[:,0]][:,[0,2]];winding=A[:,0]*B[:,1]-A[:,1]*B[:,0];assert np.all(winding<0);area=float(np.abs(winding).sum()*.5);expect=(x1-x0)*(z1-z0);assert abs(area-expect)<.10
# Actual raster triangle intersection on exact baseline and candidate geometry.
def eye_ground(mesh,verts,x,z,eye):
 a=verts[mesh[:,0]].astype(float);b=verts[mesh[:,1]].astype(float);d=verts[mesh[:,2]].astype(float);den=(b[:,2]-d[:,2])*(a[:,0]-d[:,0])+(d[:,0]-b[:,0])*(a[:,2]-d[:,2]);okden=abs(den)>1e-8
 u=np.divide((b[:,2]-d[:,2])*(x-d[:,0])+(d[:,0]-b[:,0])*(z-d[:,2]),den,out=np.full(len(den),np.nan),where=okden);w=np.divide((d[:,2]-a[:,2])*(x-d[:,0])+(a[:,0]-d[:,0])*(z-d[:,2]),den,out=np.full(len(den),np.nan),where=okden);h=1-u-w;ok=(u>=-1e-6)&(w>=-1e-6)&(h>=-1e-6)
 ys=(u*a[:,1]+w*b[:,1]+h*d[:,1])[ok];assert len(ys)>0;ground=ys.max();return float(eye-ground)
clear=[]
for q in c['views']:
 x,z,eye=q['x'],q['z'],q['eye'];base=eye_ground(g[~keep],old,x,z,eye);detail=eye_ground(m,v,x,z,eye);assert abs(base-1.65)<.002 and abs(detail-q['candidate_eye_clearance_m'])<.002
 clear.append({'baseline_m':base,'candidate_m':detail,'translated_m':q['translated_m']})
# Source cell classification audit uses fixed rectangle and verified
# two-date common water footprint; no claim source bank class permanent.
s=33.74669813433422;o=511;u=(220+(np.arange(800)+.5)*.3-o)*s;t=(410+(np.arange(800)+.5)*.3-o)*s;Z,X=np.meshgrid(t,u,indexing='ij');sel=(X>=x0)&(X<=x1)&(Z>=z0)&(Z<=z1)
x0i,y0i,x1i,y1i=source['footprint_extent_pixels'];q=np.zeros((800,800),bool);q[y0i:y1i,x0i:x1i]=np.frombuffer(base64.b64decode(source['mask_base64']),np.uint8).reshape(y1i-y0i,x1i-x0i)>0
counts={};cache=p/'data/satellite-cache'
for date in ['2024-10-28','2024-11-07','2024-11-17']:
 fp=cache/f'cp017-native-{date}-scl.tif';assert hashlib.sha256(fp.read_bytes()).hexdigest()==source['hashes'][date]['scl'];cl=gdal.Open(str(fp)).ReadAsArray();sel2=sel&~q;counts[date]={str(int(a)):int(b) for a,b in zip(*np.unique(cl[sel2],return_counts=True))}
# Matched actual images, independent visual region distribution (not photo error).
imgs=[]
for i in [1,2,3]:
 a=np.array(Image.open(p/f'egl-cp024-screened-baseline-{i}.png')).astype(float);b=np.array(Image.open(p/f'egl-cp024-screened-detail-{i}.png')).astype(float);diff=abs(a-b)
 imgs.append({'pair':i,'whole_rgb_MAE_255':float(diff.mean()),'lower_third_rgb_MAE_255':float(diff[300:].mean()),'upper_40percent_rgb_MAE_255':float(diff[:180].mean())})
out={'original_vertices_byte_exact':True,'retained_terrain_indices_byte_exact':True,'all_water_vertices_and_indices_exact':True,'retained_plane_source_footprint_area_m2':prior['source_footprint_area_m2'],'refined_projected_area_m2':area,'expected_rectangle_area_m2':expect,'consistent_winding':True,'actual_camera_ray_clearances':clear,'source_patch_scene_grid_cells':int(sel.sum()),'outside_common_water_cells':int((sel&~q).sum()),'outside_common_water_source_class_counts':counts,'same_camera_actual_render_pairs':imgs,'scope':'Source optical SCL broad classes and held date mixed; 10.12m scene sampling, SCL native20m; no exact stone/bank/location or weather claims. Actual native EGL, not browser.'}
(p/'data/cp024-visual-validation.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out,indent=2))
