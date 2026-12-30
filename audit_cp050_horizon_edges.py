#!/usr/bin/env python3
"""Actual far terrain adjacent visible sky edge continuity proxy.
Same geometry and source curve; no photo accuracy."""
from pathlib import Path
import json,numpy as np
from PIL import Image
p=Path(__file__).parent;d=p/'data';rows=[]
def decode(f):
 A=np.asarray(Image.open(f),dtype=np.uint32);N=(A[:,:,0]<<16)|(A[:,:,1]<<8)|A[:,:,2];return N.astype(float)/16-200000,N>0
for j,i in enumerate([1,3,5,7,9,10],1):
 x,M=decode(p/f'egl-cp049-peak-world-x-view-{j}.png');z,_=decode(p/f'egl-cp049-peak-world-z-view-{j}.png')
 far=M&(np.maximum(abs(x+33.74609375),abs(z+33.74609375))>21000.)
 sky=np.asarray(Image.open(p/f'egl-cp050-mask-view-{i}.png'))[:,:,0]>127
 a=np.asarray(Image.open(p/f'egl-cp049-candidate-view-{i}.png'),float);b=np.asarray(Image.open(p/f'egl-cp050-candidate-view-{i}.png'),float)
 # Exact adjacency only where prior data far screenshot still terrain in
 # selected current mask (local CP049 source changes cannot alter this far ring).
 sel=sky[:-1]&~sky[1:]&far[1:];old=np.abs(a[:-1]-a[1:])[sel];new=np.abs(b[:-1]-b[1:])[sel]
 rows.append({'view':i,'far_adjacent_sky_pixel_pairs':int(sel.sum()),'old_new_mean_abs_channel_255':[float(old.mean()),float(new.mean())] if sel.any() else [],'old_new_median_abs_channel_255':[float(np.median(old)),float(np.median(new))] if sel.any() else []})
(d/'cp050-far-edge-audit.json').write_text(json.dumps({'scope':'Actual subtle far-terrain sky-edge continuity proxy, not real world pixel truth. Geometry unchanged.','views':rows},indent=2)+'\n');print(rows)
