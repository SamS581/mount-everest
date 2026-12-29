#!/usr/bin/env python3
"""Source-constrained western scenery material and an illustrative afternoon Sun.
Not present conditions, measured BRDF, route, or glacier morphology reconstruction.
"""
import json,base64,hashlib,math,datetime
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter,map_coordinates
from osgeo import gdal
root=Path(__file__).parent;d=root/'data';gdal.UseExceptions()
meta=json.loads((d/'west-vista-spectral-acquisition.json').read_text())
lod=json.loads((d/'lod-report.json').read_text());step=lod['step_m']
A=np.zeros((1024,1024),dtype=np.float32)
for j in range(4):
 for i in range(4):
  im=np.asarray(Image.open(d/'source-cache'/f'12-{3035+i}-{1714+j}.png')).astype(float);A[j*256:(j+1)*256,i*256:(i+1)*256]=im[:,:,0]*256+im[:,:,1]+im[:,:,2]/256-32768
for asset in ('mountain-dem.json','nuptse-dem.json'):
 m=json.loads((d/asset).read_text());buf=np.frombuffer(base64.b64decode(m['b64']),np.uint8).reshape(m['height'],m['width'],5)
 h=np.ascontiguousarray(buf[:,:,:2]).view('<u2').reshape(m['height'],m['width'])*m['height_scale']+m['height_offset']
 A[m['R0']:m['R1']+1,m['C0']:m['C1']+1]=h[::m['sub'],::m['sub']]
gy,gx=np.gradient(A,step);l=np.sqrt(1+gx*gx+gy*gy);nx=-gx/l;nz=-gy/l;nn=1/l
C,R=meta['dem_pixel_center'];win=meta['dem_window'];N=meta['size'];q=np.arange(N)+.5;cc,rr=np.meshgrid(C-win+q*2*win/N,R-win+q*2*win/N)
n=np.stack([map_coordinates(a,[rr,cc],order=1,mode='nearest') for a in [nx,nn,nz]],axis=-1)
stac=json.loads((d/'satellite-acquisition.json').read_text())
def sample(date,band):
 p=d/'satellite-cache'/f'west-vista-{date}-{band}.tif';a=gdal.Open(str(p)).ReadAsArray()
 if band=='scl':return a
 rb=meta['dates'][date]['bands'][band]['assets'][0]['raster:bands'][0];assert rb['scale']==.0001 and rb['offset']==-.1
 return a.astype(float)*rb['scale']+rb['offset']
def fields(date):
 s=sample(date,'scl');rgb=np.stack([sample(date,b) for b in ('red','green','blue')],axis=-1);ps=stac['dates'][date]['items'];az,el=np.radians([np.median([f['properties']['view:sun_azimuth'] for f in ps]),np.median([f['properties']['view:sun_elevation'] for f in ps])])
 sun=np.array([math.sin(az)*math.cos(el),math.sin(el),-math.cos(az)*math.cos(el)]);cos=np.maximum(0,n@sun)
 valid=np.isin(s,[4,5,6,11])&np.all(rgb>.018,axis=-1)&np.all(rgb<1.4,axis=-1)&(cos>.28)
 return s,rgb/(.3+.7*cos[:,:,None]),valid,sun
s,rgb,v,sun=fields('2024-11-07');h,hRGB,hv,hsun=fields('2024-11-17')
prior=json.loads((d/'satellite-appearance.json').read_text())
def unpack(key):
 a=prior[key];return np.frombuffer(base64.b64decode(a['b64']),np.uint8).reshape(a['height'],a['width'],3)/255.
m0=unpack('mask');t0=unpack('tint')
coarseMask=np.stack([map_coordinates(m0[:,:,i],[(rr+.5)/2-.5,(cc+.5)/2-.5],order=1,mode='nearest') for i in range(2)],axis=-1)
coarseTint=np.stack([map_coordinates(t0[:,:,i],[(rr+.5)/4-.5,(cc+.5)/4-.5],order=1,mode='nearest') for i in range(3)],axis=-1)*.9+.55
result=np.ones_like(rgb);holdExpect=np.ones_like(rgb);confidence=np.zeros_like(v,dtype=float);snow=s==11
for cls in (False,True):
 valid=v&(snow==cls);assert valid.sum()>100;med=np.median(rgb[valid],axis=0);holdExpect[(h==11)==cls]=med;raw=np.clip(rgb/med,.42,1.58)
 W=gaussian_filter(valid.astype(float),.65);part=np.stack([gaussian_filter(raw[:,:,i]*valid,.65)/np.maximum(W,.001) for i in range(3)],axis=-1);use=snow==cls;result[use]=part[use];confidence[use]=W[use]
conf=np.clip(confidence,0,1);known=np.isin(s,[4,5,6,11]);K=gaussian_filter(known.astype(float),.6);p=gaussian_filter((known&snow).astype(float),.6)/np.maximum(K,.001)
# Equal-weight two independently acquired training dates; no tuning using held-out date.
oct_path=d/'satellite-cache'/'west-vista-2024-10-28-scl.tif'
audit=json.loads((d/'west-autumn-source-audit.json').read_text())
assert hashlib.sha256(oct_path.read_bytes()).hexdigest()==audit['2024-10-28']['bands']['scl']['sha256']
oct_s=gdal.Open(str(oct_path)).ReadAsArray();oct_known=np.isin(oct_s,[4,5,6,11]);oct_snow=oct_s==11
both=known&oct_known;holdKnown=np.isin(h,[4,5,6,11]);held=both&holdKnown
p0=p.copy();combined=gaussian_filter((known&snow).astype(float)+(oct_known&oct_snow).astype(float),.6)
total=gaussian_filter(known.astype(float)+oct_known.astype(float),.6)
p=combined/np.maximum(total,.001);K=np.clip(total,0,1)
# Reflectance ratios from Nov7 remain useful where class agrees; decrease
# confidence in the date-specific tint where its class differs materially.
conf*=np.where(both&(snow!=oct_snow),.55,1.)
def binary_error(x):return {'n':int(held.sum()),'MAE':float(np.abs(x[held]-(h[held]==11)).mean())}
def pack(a):
 raw=np.ascontiguousarray(np.round(a).astype(np.uint8)).tobytes();return dict(width=a.shape[1],height=a.shape[0],sha256=hashlib.sha256(raw).hexdigest(),b64=base64.b64encode(raw).decode())
out={'mask':pack(np.stack([p,K,conf],axis=-1)*255),'tint':pack((np.clip(result,.42,1.58)-.42)/1.16*255),'center_dem_pixels':[C,R],'window_dem_pixels':win}
target=hRGB/holdExpect;mask=hv&v&(s==h)&(coarseMask[:,:,1]>.5)&(conf>.7)
def err(x):return {'n':int(mask.sum()),'mean_abs_ratio_error':float(np.abs(x[mask]-target[mask]).mean())}
fused=result*(conf[:,:,None]*.85)+coarseTint*(1-conf[:,:,None]*.85)
# Example afternoon illumination motivated by the reference description and
# EXIF 15:27 on October 19. Assume Nepal local time (+05:45), unverified.
# Astronomical approximation only, independent of satellite training Sun.
lat=math.radians(27.99);lon=86.9;local=15+27/60;timezone=5.75;day=datetime.date(2009,10,19).timetuple().tm_yday
gamma=2*math.pi/365*(day-1+(local-12)/24)
eq=229.18*(.000075+.001868*math.cos(gamma)-.032077*math.sin(gamma)-.014615*math.cos(2*gamma)-.040849*math.sin(2*gamma))
decl=.006918-.399912*math.cos(gamma)+.070257*math.sin(gamma)-.006758*math.cos(2*gamma)+.000907*math.sin(2*gamma)-.002697*math.cos(3*gamma)+.00148*math.sin(3*gamma)
hour=math.radians((local*60+eq+4*lon-60*timezone)/4-180)
el=math.asin(math.sin(lat)*math.sin(decl)+math.cos(lat)*math.cos(decl)*math.cos(hour));az=(math.atan2(math.sin(hour),math.cos(hour)*math.sin(lat)-math.tan(decl)*math.cos(lat))+math.pi)%(2*math.pi)
light=np.array([math.sin(az)*math.cos(el),math.sin(el),-math.cos(az)*math.cos(el)]);H=light[[0,2]]/np.linalg.norm(light[[0,2]]);tan=light[1]/np.linalg.norm(light[[0,2]])
# Actual source-DEM broad direct-light shadow ray estimate, 512 source grid
# centers at two-native-sample spacing, no fabricated photographic shadows.
Q=np.arange(512)*2+.5;CC,RR=np.meshgrid(Q,Q);height=map_coordinates(A,[RR,CC],order=1,mode='nearest');maxH=np.full(height.shape,-10.)
for t in np.arange(2,12000/step,2):
 x=CC+H[0]*t;z=RR+H[1]*t;valid=(x>=0)&(x<=1023)&(z>=0)&(z<=1023)
 alt=map_coordinates(A,[z,x],order=1,mode='nearest');maxH=np.maximum(maxH,np.where(valid,(alt-height-5)/(t*step),-10))
sh=np.clip((tan-maxH+.025)/.053,0,1);out['shadow']=pack(np.stack([sh,sh,sh],axis=-1)*255);out['sun_east_up_south']=light.tolist()
(d/'west-vista-material.json').write_text(json.dumps(out,separators=(',',':'))+'\n')
report={'snow_heldout_nov7':binary_error(p0),'snow_heldout_two_training_dates':binary_error(p),'training_source_oct28_sha256':hashlib.sha256(oct_path.read_bytes()).hexdigest(),'training_valid':int(v.sum()),'heldout_valid':int(hv.sum()),'heldout_prior_ratio':err(coarseTint),'heldout_west_ratio':err(fused),'scene_sun_east_up_south':light.tolist(),'assumed_afternoon_azimuth_deg':math.degrees(az),'assumed_afternoon_elevation_deg':math.degrees(el),'shadow_resolution':512,'estimated_source_shadow_samples':int(sh.size),'limits':'Two-date equal-weight snow-class training (Oct28 and Nov7), held-out Nov17 classification; not exact physical snow thickness or current conditions. November7 RGB still used with reduced confidence in disagreement. Nuptse source geometry included in broad physical shadow and estimated incidence. Fine source training and independently dated holdout on same-class known positive reflectance. Relative source tint with bounded incidence correction, not calibrated albedo or exact image render comparison. Late-afternoon illustration assumes Nepal clock time in unverified reference EXIF; source-time shadows computed from DEM, not measured shadow or present conditions.'}
(d/'west-vista-material-report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
