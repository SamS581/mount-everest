#!/usr/bin/env python3
"""Independent lightweight geometry-volume corroboration of existing sibling mask.
No mesh triangle load/native renderer or navigation information."""
from pathlib import Path
import json,hashlib,math
import numpy as np
from PIL import Image
p=Path('.');d=p/'data';cam=json.load(open(p/'egl-camera.json'));atlas=json.load(open(d/'cp076-material-atlas.json'))
checks=json.load(open(d/'cp076-mask-validation.json'));assert not checks['gate'] and checks['rows'][0]['eligible_pixels']==1169
f=p/'egl-cp076-mask-view-1.png';assert hashlib.sha256(f.read_bytes()).hexdigest()==checks['rows'][0]['sha256']
a=np.asarray(Image.open(f).convert('RGB'));rows,cols=np.where(a[:,:,0]>127)
# Actual rendered native mask already tests world-space interpolated surface
# position against source atlas and radius, independent ray check below only
# corroborates the same known shared model volume. Not a new depth render.
C=np.array(atlas['centre_model_m']);A=np.load if False else np.memmap(p/'cp037-snow-vb.bin',dtype='<f4',mode='r').reshape(-1,8)
# Chunked vertex bounding-height read; no triangle load, no heavy mesh.
lo=1.e9;hi=-1.e9;count=0
for off in range(0,len(A),100000):
 b=A[off:off+100000,:3];q=np.square(b[:,0]-C[0])+np.square(b[:,2]-C[1])<=83.**2
 if q.any():
  yy=b[q,1];lo=min(lo,float(yy.min()));hi=max(hi,float(yy.max()));count+=int(q.sum())
assert count>0
v=cam['views'][2];E=np.array([v['x'],v['eye'],v['z']]);tx,tz=cam['target']
yaw=v.get('yaw',math.atan2(tx-E[0],-(tz-E[2])));pitch=v.get('pitch',math.atan2(v['targetY']-(E[1]-1.65),math.hypot(tx-E[0],tz-E[2]))*.76)
norm=lambda q:q/np.linalg.norm(q,axis=-1,keepdims=True)
F=norm(np.array([math.sin(yaw)*math.cos(pitch),math.sin(pitch),-math.cos(yaw)*math.cos(pitch)]));R=norm(np.cross(F,[0,1,0]));U=np.cross(R,F)
T=math.tan(math.pi*50/360.);X=2*(cols+.5)/800-1;Y=1-2*(rows+.5)/450
ray=norm(F+R*X[:,None]*(800/450*T)+U*Y[:,None]*T)
o=E[[0,2]]-C;rd=ray[:,[0,2]];aa=(rd*rd).sum(axis=1);bb=2*(rd@o);cc=float(o@o-83.**2);disc=bb**2-4*aa*cc
sqrt=np.sqrt(np.maximum(0,disc));t0=(-bb-sqrt)/(2*aa);t1=(-bb+sqrt)/(2*aa)
r0=E[1]+ray[:,1]*t0;r1=E[1]+ray[:,1]*t1
# Allow one native 4m vertical support cell in the audit bounding interval,
# to avoid claiming a bounds test is exact triangle/camera depth verification.
cross=(disc>=0)&(t1>0)&(np.maximum(r0,r1)>=lo-4)&(np.minimum(r0,r1)<=hi+4)
report=dict(scope='Independent actual fixed camera ray vs same world-fixed physical material patch bounding volume, actual prior mask supplies exact visibility. Bounding test not terrain depth, independent photo accuracy, actual site or route.',sibling_mask_pixels=len(rows),source_mask_sha256=checks['rows'][0]['sha256'],patch_native_vertex_count=count,patch_model_y_range_m=[lo,hi],positive_rays_intersect_shared_patch_bound=int(cross.sum()),all_shared_volume=bool(cross.all()),projected_bbox_px=[int(cols.min()),int(rows.min()),int(cols.max()),int(rows.max())],separation_model_horizontal_m=float(np.linalg.norm(o)),gate=bool(cross.all()))
(d/'cp077-shared-surface-audit.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
