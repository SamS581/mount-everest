#!/usr/bin/env python3
"""Frozen actual depth-tested class gate and exact-image regression after render."""
from pathlib import Path
import sys,json,hashlib
from PIL import Image
import numpy as np
p=Path(__file__).parent
images=[]
for i in range(1,4):
 f=p/f'egl-cp057-mask-view-{i}.png';a=np.asarray(Image.open(f).convert('RGB'))
 assert a.shape==(450,800,3) and np.array_equal(a[:,:,0],a[:,:,1]) and np.array_equal(a[:,:,0],a[:,:,2])
 mask=a[:,:,0]>25
 images.append(dict(view=i,visible_class_pixels=int(mask.sum()),visible_class_fraction=float(mask.mean()),high_confidence_pixels=int((a[:,:,0]>216).sum()),mask_sha256=hashlib.sha256(f.read_bytes()).hexdigest()))
gate=all(x['visible_class_fraction']>=.01 for x in images)
if '--gate' not in sys.argv:
 assert gate
 for x in images:
  i=x['view'];m=np.asarray(Image.open(p/f'egl-cp057-mask-view-{i}.png').convert('RGB'))[:,:,0];bf=p/f'egl-cp057-baseline-view-{i}.png';cf=p/f'egl-cp057-ice-view-{i}.png';b=np.asarray(Image.open(bf).convert('RGB'));c=np.asarray(Image.open(cf).convert('RGB'));delta=np.abs(b.astype('i2')-c.astype('i2'))
  x.update(full_mean_abs_rgb=float(delta.mean()),changed_rgb_gt5_fraction=float((delta.max(2)>5).mean()),class_mean_abs_rgb=float(delta[m>25].mean()),outside_exact_mask_max_abs_rgb=int(delta[m==0].max()),baseline_sha256=hashlib.sha256(bf.read_bytes()).hexdigest(),candidate_sha256=hashlib.sha256(cf.read_bytes()).hexdigest())
report={'scope':'Actual native depth-tested historical class mask and identical model geometry, camera and light; image differences not accuracy measurements.','mask_gate_min_fraction':.01,'actual_visibility_pass':gate,'views':images}
(p/('data/cp057-actual-'+('mask' if '--gate' in sys.argv else 'comparison')+'.json')).write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2));assert gate
