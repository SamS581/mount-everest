#!/usr/bin/env python3
"""Validate exact preserved source arrays, projected topology/footprint and
modeled local view clearance. No claim of real bank access or surveyed depth."""
from pathlib import Path
import json,base64,hashlib
import numpy as np
from PIL import Image,ImageDraw
p=Path(__file__).parent;q=json.loads((p/'data/cp021-pond-footprint.json').read_text());r=json.loads((p/'data/cp021-lake-mesh-report.json').read_text())
v=np.fromfile(p/'lake-vb.bin','<f4').reshape(-1,8);f=np.fromfile(p/'lake-idx.bin','<u4').reshape(-1,3);old=np.fromfile(p/'mesh-vb.bin','<f4').reshape(-1,8);oldf=np.fromfile(p/'mesh-idx.bin','<u4').reshape(-1,3)
assert np.array_equal(old,v[:len(old)])
s=33.74669813433422;c=old[:,0]/s+511;rr=old[:,2]/s+511
inside=(c>=246-.001)&(c<=264+.001)&(rr>=490-.001)&(rr<=514+.001);remove=inside[oldf].all(axis=1)
assert np.array_equal(oldf[~remove],f[:(~remove).sum()])
t=f[-r['water_triangles']:];mesh=f[-r['water_triangles']-r['replacement_terrain_triangles']:-r['water_triangles']]
A=v[mesh[:,1]][:,[0,2]]-v[mesh[:,0]][:,[0,2]];B=v[mesh[:,2]][:,[0,2]]-v[mesh[:,0]][:,[0,2]];cross=A[:,0]*B[:,1]-A[:,1]*B[:,0]
area=float(np.sum(np.abs(cross))*.5);expected=18*24*s*s;assert np.all(cross<0) and abs(area-expected)<.3
x0,y0,x1,y1=q['footprint_extent_pixels'];m=np.frombuffer(base64.b64decode(q['mask_base64']),np.uint8).reshape(y1-y0,x1-x0).astype(bool)
a=Image.new('1',(m.shape[1]*8,m.shape[0]*8));draw=ImageDraw.Draw(a);xy=(v[:,[0,2]]/s+511-np.array([220,410]))/.3-np.array([x0,y0])
for i in t:draw.polygon([tuple(p*8) for p in xy[i]],fill=1)
b=np.array(a)[4::8,4::8];iou=float((b&m).sum()/(b|m).sum());assert iou>.99
# Independent barycentric intersection against the actual fine triangle mesh.
clear=[]
for view in r['views']:
 x,z=view['x'],view['z'];a=v[mesh[:,0]].astype(float);b=v[mesh[:,1]].astype(float);c=v[mesh[:,2]].astype(float);D=(b[:,2]-c[:,2])*(a[:,0]-c[:,0])+(c[:,0]-b[:,0])*(a[:,2]-c[:,2]);u=((b[:,2]-c[:,2])*(x-c[:,0])+(c[:,0]-b[:,0])*(z-c[:,2]))/D;w=((c[:,2]-a[:,2])*(x-c[:,0])+(a[:,0]-c[:,0])*(z-c[:,2]))/D;h=1-u-w;ok=(u>=-1e-7)&(w>=-1e-7)&(h>=-1e-7);assert ok.sum()>=1;ground=(u*a[:,1]+w*b[:,1]+h*c[:,1])[ok][0];clear.append(float(view['eye']-ground))
assert max(abs(np.array(clear)-1.65))<.001
report={'original_vertices_byte_exact':True,'retained_indices_byte_exact':True,'replacement_projected_area_m2':area,'expected_area_m2':expected,'consistent_winding':True,'raster_iou_training_footprint':iou,'camera_height_above_modeled_mesh_m':clear,'unchanged_selected_portable_sha256':hashlib.sha256((p/'everest.html').read_bytes()).hexdigest(),'unchanged_historical_portable_sha256':hashlib.sha256((p/'everest-historic-1984.html').read_bytes()).hexdigest() if (p/'everest-historic-1984.html').exists() else None}
(p/'data/cp021-lake-validation.json').write_text(json.dumps(report,indent=2)+'\n');print(report)
