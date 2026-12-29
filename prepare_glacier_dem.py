#!/usr/bin/env python3
"""Bounded additional source DSM, scene visualization only.
No real hiking or climbing guidance; no survey or absolute-accuracy claim.
"""
import json,math,base64,hashlib
from pathlib import Path
from osgeo import gdal
import numpy as np
from scipy.ndimage import map_coordinates,convolve
root=Path(__file__).parent;data=root/'data';cache=data/'satellite-cache';cache.mkdir(exist_ok=True)
gdal.UseExceptions();gdal.SetConfigOption('GDAL_DISABLE_READDIR_ON_OPEN','EMPTY_DIR');gdal.SetConfigOption('CPL_VSIL_CURL_ALLOWED_EXTENSIONS','.tif');gdal.SetConfigOption('GDAL_HTTP_MAX_RETRY','2')
m=json.loads((data/'satellite-acquisition.json').read_text())['grid']['bounds']
x0,y0,x1,y1=m;mercstep=(x1-x0)/1024;D=json.loads((data/'lod-report.json').read_text())
step=D['step_m'];R0,R1,C0,C1=480,530,288,308
pad=8;sub=8
def ll(c,r):
 x=x0+(c+.5)*mercstep;y=y1-(r+.5)*mercstep
 return x/6378137*180/math.pi,(2*np.arctan(np.exp(y/6378137))-math.pi/2)*180/math.pi
def cr(lon,lat):
 x=lon*math.pi/180*6378137;y=np.log(np.tan(math.pi/4+lat*math.pi/360))*6378137
 return (x-x0)/mercstep-.5,(y1-y)/mercstep-.5
left,top=ll(C0-pad,R0-pad);right,bottom=ll(C1+pad,R1+pad)
srcs=[];samples=[]
for n in [27,28]:
 stem=f'Copernicus_DSM_COG_10_N{n:02d}_00_E086_00_DEM';url=f'https://copernicus-dem-30m.s3.amazonaws.com/{stem}/{stem}.tif'
 p=cache/f'glacier-dem-{n}.tif'
 if not p.exists():
  source=gdal.Open('/vsicurl/'+url);gt=source.GetGeoTransform()
  # Retrieve an exact native window bounded by our scene; no full tile.
  a=max(0,int(math.floor((left-gt[0])/gt[1])));b=min(source.RasterXSize,int(math.ceil((right-gt[0])/gt[1])))
  ra=max(0,int(math.floor((top-gt[3])/gt[5])));rb=min(source.RasterYSize,int(math.ceil((bottom-gt[3])/gt[5])))
  assert b>a and rb>ra,(a,b,ra,rb)
  dst=gdal.Translate(str(p),source,srcWin=[a,ra,b-a,rb-ra],format='GTiff',creationOptions=['COMPRESS=DEFLATE']);dst=None;source=None
 ds=gdal.Open(str(p));v=ds.ReadAsArray().astype(float);gt=ds.GetGeoTransform();assert v.min()>1000 and v.max()<10000
 cc,rr=np.meshgrid(np.arange(v.shape[1]),np.arange(v.shape[0]))
 lon=gt[0]+(cc+.5)*gt[1];lat=gt[3]+(rr+.5)*gt[5];c,r=cr(lon,lat)
 # Fixed 1/7 subset of actual native DSM samples fully excluded from fit.
 hold=(rr+2*cc)%7==0;known=~hold;kernel=np.array([[0,1,0],[1,0,1],[0,1,0]],float)
 neighbors=convolve(v*known,kernel,mode='nearest')/np.maximum(convolve(known.astype(float),kernel,mode='nearest'),1)
 train=np.where(hold,neighbors,v)
 srcs.append(dict(url=url,crop_bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest(),shape=v.shape,geotransform=gt,source_native_arcseconds=[abs(gt[1])*3600,abs(gt[5])*3600]))
 samples.append((n,v,train,hold,gt,c,r))
 print(n,v.shape,flush=True)
a=json.loads((data/'lod-inner.json').read_text());buf=np.frombuffer(base64.b64decode(a['b64']),np.uint8).reshape(513,513,5)
base=np.ascontiguousarray(buf[:,:,:2]).view('<i2').reshape(513,513).astype(float)
def old(c,r):
 u=np.clip(c-D['inner_start_px'],0,511.999999);v=np.clip(r-D['inner_start_px'],0,511.999999)
 i=u.astype(int);j=v.astype(int);f=u-i;g=v-j
 aa=base[j,i];bb=base[j,i+1];cc=base[j+1,i];dd=base[j+1,i+1]
 return np.where(f+g<=1,aa+(bb-aa)*f+(cc-aa)*g,dd+(cc-dd)*(1-f)+(bb-dd)*(1-g))
# Bias calibration against previous regional surface, not a vertical-datum transformation.
delta=[]
for n,v,train,hold,gt,c,r in samples:
 use=(~hold)&(c>=C0)&(c<=C1)&(r>=R0)&(r<=R1)
 delta.extend((v[use]-old(c[use],r[use])).tolist())
bias=float(np.median(delta))
# Stitch native windows in geographic space before interpolation so the
# two adjacent source tiles share cross-border interpolation rather than
# snapping to each tile's nearest edge.
north=next(q for q in samples if q[0]==28);south=next(q for q in samples if q[0]==27)
gt=north[4];assert abs(gt[3]+north[1].shape[0]*gt[5]-south[4][3])<1e-9
assert abs(gt[0]-south[4][0])<1e-9
stitched=np.vstack([north[2],south[2]])
def interpolate(c,r):
 lon,lat=ll(c,r);cols=(lon-gt[0])/gt[1]-.5;rows=(lat-gt[3])/gt[5]-.5
 valid=(cols>=0)&(cols<=stitched.shape[1]-1)&(rows>=0)&(rows<=stitched.shape[0]-1)
 p=np.full(lon.shape,np.nan);p[valid]=map_coordinates(stitched,[rows[valid],cols[valid]],order=1,mode='nearest')-bias
 return p
def sm(a,b,x):
 t=np.clip((x-a)/(b-a),0,1);return t*t*(3-2*t)
cc,rr=np.meshgrid(np.arange(C0,C1+1/sub,1/sub),np.arange(R0,R1+1/sub,1/sub))
baseh=old(cc,rr);alt=interpolate(cc,rr)
assert np.isfinite(alt).all()
# Smooth 4-cell source transition; no vertical exaggeration, preserve perimeter.
fade=sm(0,4,np.minimum(np.minimum(cc-C0,C1-cc),np.minimum(rr-R0,R1-rr)))
residual=np.clip(alt-baseh,-150,150)
z=baseh+fade*residual
# Uint16 0.125m precision relative to 3000m. Source interpolation at 4.22m
# is oversampling the native GLO30 ~27-31m. No claim of finer source survey.
packed=np.round((z-3000)*8).astype('<u2')
assert z.min()>3000 and z.max()<11000
reconstruct=packed.astype(float)/8+3000
# Store normals calculated from selected physical mesh (base normals are preserved on perimeter).
gy,gx=np.gradient(reconstruct,step/sub);norm=np.sqrt(1+gx*gx+gy*gy);nx=np.round(-gx/norm*127).astype(np.int8);nz=np.round(-gy/norm*127).astype(np.int8)
# Estimate equivalent source-time shadow on the original native terrain and
# local replaced region with 65m shadow marching; perimeter shadows from base.
sun=np.array(D['sun_east_up_south']);H=sun[[0,2]]/np.linalg.norm(sun[[0,2]]);tan=sun[1]/np.linalg.norm(sun[[0,2]])
def mesh_sample(c,r):
 yy=old(c,r);sel=(c>=C0)&(c<=C1)&(r>=R0)&(r<=R1)
 if np.any(sel):yy[sel]=map_coordinates(reconstruct,[(r[sel]-R0)*sub,(c[sel]-C0)*sub],order=1,mode='nearest')
 return yy
h=np.full(z.shape,-10.)
for t in np.arange(2,6500/step,2):
 x=cc+H[0]*t;y=rr+H[1]*t
 h=np.maximum(h,(mesh_sample(x,y)-reconstruct-5)/(t*step))
shadow=np.round(np.clip((tan-h+.02)/.045,0,1)*255).astype(np.uint8)
# Packed 5 channels, source data separate from previous terrain.
channels=np.empty((*packed.shape,5),np.uint8);channels[:,:,:2]=packed.view(np.uint8).reshape(*packed.shape,2);channels[:,:,2]=nx.view(np.uint8);channels[:,:,3]=nz.view(np.uint8);channels[:,:,4]=shadow
raw=channels.tobytes()
asset=dict(fade_cells=4,R0=R0,R1=R1,C0=C0,C1=C1,sub=sub,width=packed.shape[1],height=packed.shape[0],height_offset=3000,height_scale=.125,sha256=hashlib.sha256(raw).hexdigest(),b64=base64.b64encode(raw).decode())
(data/'glacier-dem.json').write_text(json.dumps(asset,separators=(',',':'))+'\n')
# Evaluate holdouts at true native sample points using the actual triangles.
def interpActual(c,r):
 u=np.clip((c-C0)*sub,0,packed.shape[1]-1-1e-6);v=np.clip((r-R0)*sub,0,packed.shape[0]-1-1e-6);i=u.astype(int);j=v.astype(int);f=u-i;g=v-j
 a=reconstruct[j,i];b=reconstruct[j,i+1];c_=reconstruct[j+1,i];d=reconstruct[j+1,i+1]
 return np.where(f+g<=1,a+(b-a)*f+(c_-a)*g,d+(c_-d)*(1-f)+(b-d)*(1-g))
rawerror=[];newerror=[];rawinner=[];newinner=[]
for n,v,train,hold,gt,c,r in samples:
 use=hold&(c>=C0)&(c<=C1)&(r>=R0)&(r<=R1);ce=c[use];re=r[use];y=v[use]-bias
 rawerror.extend(np.abs(old(ce,re)-y));newerror.extend(np.abs(interpActual(ce,re)-y))
 inner=hold&(c>=C0+4)&(c<=C1-4)&(r>=R0+4)&(r<=R1-4);ce=c[inner];re=r[inner];y=v[inner]-bias
 rawinner.extend(np.abs(old(ce,re)-y));newinner.extend(np.abs(interpActual(ce,re)-y))
def stats(a):return dict(count=len(a),MAE_m=float(np.mean(a)),median_m=float(np.median(a)),p90_m=float(np.quantile(a,.9)))
report=dict(sources=srcs,credit='Produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved.',liability='The organisations in charge of the Copernicus programme by law or by delegation do not incur any liability for any use of the Copernicus WorldDEM-30.',license='https://documentation.dataspace.copernicus.eu/APIs/SentinelHub/Data/DEM/resources/license/License-COPDEM-30.pdf',bias_calibration_m=bias,calibration_samples=len(delta),source_interval='1 arc second; varying metric scale ~27x31m',mesh_interval_m=step/sub,mesh_extent_m=[(C1-C0)*step,(R1-R0)*step],source_update_max_m=float(np.abs(reconstruct-baseh).max()),boundary_max_delta_m=float(np.max(np.abs((reconstruct-baseh)[fade==0]))),holdout_mapzen=stats(rawerror),holdout_candidate=stats(newerror),holdout_interior_mapzen=stats(rawinner),holdout_interior_candidate=stats(newinner),limit='Comparison to withheld Copernicus DSM pixels, not independent absolute vertical truth. Bias aligns local averages; it is not a vertical datum conversion. Source dates and snow/ice surface changes differ. Mesh oversamples the source, with capped source residual and a smooth edge. Not navigation data.')
(data/'glacier-dem-report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
