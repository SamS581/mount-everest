#!/usr/bin/env python3
"""Bounded inferred glacier/debris relief on verified geographic source DSM.
No mapped real crevasses, exact physical morphology or real traversal advice.
"""
import json,hashlib,base64,math
from pathlib import Path
from osgeo import gdal
import numpy as np
from scipy.ndimage import map_coordinates
d=Path(__file__).parent/'data';m=json.load(open(d/'glacier-dem.json'));rep=json.load(open(d/'glacier-dem-report.json'))
p=json.load(open(d/'glacier-context-material.json'));D=json.load(open(d/'lod-report.json'));s=D['step_m'];sub=m['sub'];W,H=m['width'],m['height'];R0,R1,C0,C1=m['R0'],m['R1'],m['C0'],m['C1']
a=np.frombuffer(base64.b64decode(m['b64']),np.uint8).reshape(H,W,5);src=np.ascontiguousarray(a[:,:,:2]).view('<u2').reshape(H,W)*m['height_scale']+m['height_offset']
mat=np.frombuffer(base64.b64decode(p['b64']),np.uint8).reshape(512,512,3)/255.
rr,cc=np.meshgrid(np.arange(H)/sub+R0,np.arange(W)/sub+C0,indexing='ij')
uvr=(rr-410)*512/240-.5;uvc=(cc-220)*512/240-.5
G,Dc,S=[map_coordinates(mat[:,:,k],[uvr,uvc],order=1,mode='nearest') for k in range(3)]
# Orientation is an artistic glacial-landform axis obtained from historical
# polygon occupancy covariance in this bounded geographic region, not flow.
mask=G>.7;xy=np.stack([cc[mask],rr[mask]],axis=-1);e,V=np.linalg.eigh(np.cov(xy.T));axis=V[:,-1];axis*=np.sign(axis[1])
u=(cc-C0)*s*axis[1]-(rr-R0)*s*axis[0];v=(cc-C0)*s*axis[0]+(rr-R0)*s*axis[1]
rng=np.random.default_rng(38042)
def noise(x,y,sx,sy):
 z=rng.random((256,256));return map_coordinates(z,[y/sy+96,x/sx+96],order=1,mode='wrap')
def sm(a,b,x):t=np.clip((x-a)/(b-a),0,1);return t*t*(3-2*t)
fade=sm(0,1.35,np.minimum(np.minimum(cc-C0,C1-cc),np.minimum(rr-R0,R1-rr)))
anchor=sm(0,.38,np.hypot(cc-np.round(cc),rr-np.round(rr)))
debris_hummock=2.4*noise(u,v,12,29)**2+.55*noise(u,v,7,14)
ice_ridge=(1-np.abs(2*noise(u+3*noise(u,v,24,37),v,10,26)-1))**2.5
ice_fold=3.3*ice_ridge+.78*noise(u,v,16,18)-.45
relief=fade*anchor*G*(Dc*debris_hummock+(1-Dc)*ice_fold)
# Quantized art modification separate from original geographic source pack.
height=src+relief;quant=np.round((height-m['height_offset'])/m['height_scale']).astype('<u2');height=quant*m['height_scale']+m['height_offset'];delta=height-src
assert np.max(abs(delta[::sub,::sub]))<1e-7 and np.max(abs(delta[fade==0]))<1e-7 and np.max(abs(delta))<4.3
gy,gx=np.gradient(height,s/sub);norm=np.sqrt(1+gx*gx+gy*gy);nx=np.round(-gx/norm*127).astype(np.int8);nz=np.round(-gy/norm*127).astype(np.int8)
# Local sculpted geometry contributes real directional heightfield cast shadow
# on top of the broad source shadow estimate. Not physically measured.
sun=np.array(D['sun_east_up_south']);Hdir=sun[[0,2]]/np.linalg.norm(sun[[0,2]]);tan=sun[1]/np.linalg.norm(sun[[0,2]]);step=s/sub
X,Y=np.meshgrid(np.arange(W),np.arange(H));horizon=np.full(height.shape,-10.)
for t in np.arange(1,100/step,1):
 x=X+Hdir[0]*t;y=Y+Hdir[1]*t;valid=(x>=0)&(x<=W-1)&(y>=0)&(y<=H-1)
 alt=map_coordinates(height,[y,x],order=1,mode='nearest');horizon=np.maximum(horizon,np.where(valid,(alt-height-.1)/(t*step),-10.))
vis=np.clip((tan-horizon+.04)/.11,0,1);sh=np.round(a[:,:,4]*vis).astype(np.uint8)
out=np.empty(a.shape,np.uint8);out[:,:,:2]=quant.view(np.uint8).reshape(H,W,2);out[:,:,2]=nx.view(np.uint8);out[:,:,3]=nz.view(np.uint8);out[:,:,4]=sh
raw=out.tobytes();asset={k:v for k,v in m.items() if k not in ('b64','sha256')};asset['sha256']=hashlib.sha256(raw).hexdigest();asset['b64']=base64.b64encode(raw).decode()
(d/'glacier-relief.json').write_text(json.dumps(asset,separators=(',',':'))+'\n')
# Re-evaluate source-native held-out pixels independently after modeled relief;
# the older report remains the measured-only geometry source comparison.
bounds=json.load(open(d/'satellite-acquisition.json'))['grid']['bounds'];x0,y0,x1,y1=bounds;mercstep=(x1-x0)/1024
def cr(lon,lat):
 x=lon*math.pi/180*6378137;y=np.log(np.tan(math.pi/4+lat*math.pi/360))*6378137
 return (x-x0)/mercstep-.5,(y1-y)/mercstep-.5
def interp(arr,c,r):
 u=np.clip((c-C0)*sub,0,W-1-1e-6);v=np.clip((r-R0)*sub,0,H-1-1e-6);i=u.astype(int);j=v.astype(int);f=u-i;g=v-j;A=arr[j,i];B=arr[j,i+1];C=arr[j+1,i];Q=arr[j+1,i+1]
 return np.where(f+g<=1,A+(B-A)*f+(C-A)*g,Q+(C-Q)*(1-f)+(B-Q)*(1-g))
errs=[[],[]]
for n in [27,28]:
 path=d/'satellite-cache'/f'glacier-dem-{n}.tif';ds=gdal.Open(str(path));z=ds.ReadAsArray().astype(float);gt=ds.GetGeoTransform();C,R=np.meshgrid(np.arange(z.shape[1]),np.arange(z.shape[0]));c,r=cr(gt[0]+(C+.5)*gt[1],gt[3]+(R+.5)*gt[5]);hold=((R+2*C)%7==0)&(c>=C0)&(c<=C1)&(r>=R0)&(r<=R1);target=z[hold]-rep['bias_calibration_m']
 for i,arr in enumerate([src,height]):errs[i].extend(np.abs(interp(arr,c[hold],r[hold])-target))
q={'source_sha256':m['sha256'],'modeled_sha256':asset['sha256'],'authored_relief_min_max_m':[float(delta.min()),float(delta.max())],'source_anchors_preserved_count':int(delta[::sub,::sub].size),'source_anchor_max_delta_m':float(np.max(abs(delta[::sub,::sub]))),'exact_boundary_max_delta_m':float(np.max(abs(delta[fade==0]))),'historical_glacier_axis_for_art':axis.tolist(),'historical_mask_mean_inside':float(G.mean()),'historical_debris_mean_inside':float(Dc.mean()),'source_holdout_count':len(errs[0]),'source_only_MAE_m':float(np.mean(errs[0])),'source_plus_inferred_relief_MAE_m':float(np.mean(errs[1])),'limits':'Separate inferred broad subsource glacier surface relief, masked by historic outline/debris polygons. Native source resolution remains 1 arcsecond. Orientation based on polygon occupancy, not actual flow or local measured formations. No real-world ascent/hazard or access claim.'}
(d/'glacier-relief-report.json').write_text(json.dumps(q,indent=2)+'\n');print(json.dumps(q,indent=2))
