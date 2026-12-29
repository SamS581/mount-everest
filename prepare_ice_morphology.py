#!/usr/bin/env python3
"""CP012, artistic glacial landform study, not surveyed ice or a climb guide."""
from pathlib import Path
import json,hashlib,base64
import numpy as np
from scipy.ndimage import map_coordinates
p=Path(__file__).parent/'data';m=json.load(open(p/'glacier-relief.json'));s=json.load(open(p/'lod-report.json'))['step_m'];W,H=m['width'],m['height'];R0,R1,C0,C1=m['R0'],m['R1'],m['C0'],m['C1'];sub=m['sub'];step=s/sub
buf=np.frombuffer(base64.b64decode(m['b64']),np.uint8).reshape(H,W,5);old=np.ascontiguousarray(buf[:,:,:2]).view('<u2').reshape(H,W)*m['height_scale']+m['height_offset'];mat=np.frombuffer(base64.b64decode(json.load(open(p/'glacier-context-material.json'))['b64']),np.uint8).reshape(512,512,3)/255.
rr,cc=np.meshgrid(np.arange(H)/sub+R0,np.arange(W)/sub+C0,indexing='ij'); G,Dc,S=[map_coordinates(mat[:,:,k],[(rr-410)*512/240-.5,(cc-220)*512/240-.5],order=1,mode='nearest') for k in range(3)]
u=(cc-C0)*s+.14*(rr-R0)*s;v=(rr-R0)*s-.14*(cc-C0)*s
rng=np.random.default_rng(129410)
def noise(x,y,sx,sy):return map_coordinates(rng.random((256,256)),[y/sy+90,x/sx+90],order=1,mode='wrap')
def sm(a,b,x):t=np.clip((x-a)/(b-a),0,1);return t*t*(3-2*t)
edge=sm(0,2,np.minimum(np.minimum(cc-C0,C1-cc),np.minimum(rr-R0,R1-rr)));anchor=sm(0,.35,np.hypot(cc-np.round(cc),rr-np.round(rr)))
# Irregular frozen ice towers/ridges inspired by the openly licensed Khumbu photograph.
# Offset warped anisotropic cellular fields create variable coherent ridges rather
# than periodic stripes; debris remains distinct and less angular.
warp=(noise(u,v,39,53)-.5)*26
f1=noise(u+warp,v,15,31);f2=noise(u,v+warp*.8,36,15);crest=(1-np.abs(2*f1-1))**4
cross=(1-np.abs(2*f2-1))**3
ice=8.7*crest*(.35+.65*noise(u,v,51,49))+2.5*cross-1.75
hummock=3.5*(noise(u+warp,v,19,41)**2-.25)
relief=edge*anchor*G*(Dc*hummock+(1-Dc)*ice)
Q=np.round((old+relief-m['height_offset'])/m['height_scale']).astype('<u2');h=Q*m['height_scale']+m['height_offset'];delta=h-old
assert np.max(abs(delta[::sub,::sub]))<1e-7 and np.max(abs(delta[edge==0]))<1e-7
# Recompute geometry normal and conservative direct shadow over the modified
# surface; preserve inherited source broad shadow.
gy,gx=np.gradient(h,step);norm=np.sqrt(1+gx*gx+gy*gy);nx=np.round(-gx/norm*127).astype(np.int8);nz=np.round(-gy/norm*127).astype(np.int8)
sun=np.array(json.load(open(p/'lod-report.json'))['sun_east_up_south']);hd=sun[[0,2]]/np.linalg.norm(sun[[0,2]]);tan=sun[1]/np.linalg.norm(sun[[0,2]]);X,Y=np.meshgrid(np.arange(W),np.arange(H));hor=np.full(h.shape,-10.)
for t in np.arange(1,140/step,1):
 x=X+hd[0]*t;y=Y+hd[1]*t;ok=(x>=0)&(x<=W-1)&(y>=0)&(y<=H-1);a=map_coordinates(h,[y,x],order=1,mode='nearest');hor=np.maximum(hor,np.where(ok,(a-h-.1)/(t*step),-10.))
new=np.array(buf);new[:,:,:2]=Q.view(np.uint8).reshape(H,W,2);new[:,:,2]=nx.view(np.uint8);new[:,:,3]=nz.view(np.uint8);new[:,:,4]=np.round(buf[:,:,4]*np.clip((tan-hor+.04)/.11,0,1)).astype(np.uint8)
new[edge==0]=buf[edge==0];raw=new.tobytes();out={**m,'b64':base64.b64encode(raw).decode(),'sha256':hashlib.sha256(raw).hexdigest()};(p/'ice-morphology.json').write_text(json.dumps(out,separators=(',',':'))+'\n')
report={'source_selected_CP011':m['sha256'],'candidate_sha256':out['sha256'],'model_delta_m':[float(delta.min()),float(delta.max())],'grid_step_m':step,'native_source_anchor_count':len(delta[::sub,::sub].ravel()),'native_source_guard_max_delta':float(np.max(abs(delta[::sub,::sub]))),'edge_guard_max_delta':float(np.max(abs(delta[edge==0]))),'modeled_changed_cells':int(np.count_nonzero(delta)),'limits':'Inferred source-constrained historic icy landform morphology, not measured glacier form, current conditions, access or routes. Native spatial source resolution is 1 arcsecond, not grid spacing.'};(p/'ice-morphology-report.json').write_text(json.dumps(report,indent=2)+'\n');print(report)
