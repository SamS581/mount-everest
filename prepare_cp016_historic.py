#!/usr/bin/env python3
"""Separate historical scenic-study terrain, not a modern map or ascent route.
Uses checksum-verified Owen King CC BY 4.0 1984 photographic DEM (Zenodo v2).
The current selected viewer is untouched. All geometry, including outer
transition, is world-fixed, measured historic interior and modern context.
"""
import base64,hashlib,json,math,sys,gzip
from pathlib import Path
import numpy as np
from scipy.ndimage import map_coordinates, distance_transform_edt,gaussian_filter
from osgeo import gdal
root=Path(__file__).parent;d=root/'data';gdal.UseExceptions()
def j(s):return json.loads((d/(s+'.json')).read_text())
def decoded(q,h,w,unsigned=False):
 raw=base64.b64decode(q['b64']);a=np.frombuffer(raw,np.uint8).reshape(h,w,5)
 return np.ascontiguousarray(a[:,:,:2]).view('<u2' if unsigned else '<i2').reshape(h,w).astype(np.float32)
lod=j('lod-report');s=lod['step_m'];o=lod['origin_px'];coarse=decoded(j('lod-coarse'),256,256);inner=decoded(j('lod-inner'),513,513)
west=j('west-vista-terrain');wh=decoded(west,west['height'],west['width'])
patches=[]
for name in ('mountain-dem','nuptse-dem','glacier-dem'):
 q=j(name);h=decoded(q,q['height'],q['width'],True)*q['height_scale']+q['height_offset'];patches.append((q,h))
def current(r,c):
 a=map_coordinates(coarse,[r/4,c/4],order=1,mode='nearest')
 a=np.where((r>=256)&(r<=768)&(c>=256)&(c<=768),map_coordinates(inner,[r-256,c-256],order=1,mode='nearest'),a)
 a=np.where((r>=west['R0'])&(r<=west['R1'])&(c>=west['C0'])&(c<=west['C1']),map_coordinates(wh,[r-west['R0'],c-west['C0']],order=1,mode='nearest'),a)
 for q,h in patches:
  a=np.where((r>=q['R0'])&(r<=q['R1'])&(c>=q['C0'])&(c<=q['C1']),map_coordinates(h,[(r-q['R0'])*q['sub'],(c-q['C0'])*q['sub']],order=1,mode='nearest'),a)
 return a
p=root/'cp016-historical-dem-v2.tif';raw=p.read_bytes();assert hashlib.md5(raw).hexdigest()=='a374ce38bc967b2b22d7533ce3515937'
src=gdal.Open(str(p));h=src.ReadAsArray();valid=np.isfinite(h)&(h>5000)&(h<9000)
mask=h.copy();mask[~valid]=-999
mem=gdal.GetDriverByName('MEM').Create('',src.RasterXSize,src.RasterYSize,1,gdal.GDT_Float32);mem.SetProjection(src.GetProjection());mem.SetGeoTransform(src.GetGeoTransform());mem.GetRasterBand(1).SetNoDataValue(-999);mem.GetRasterBand(1).WriteArray(mask)
# World grid centre registration exactly follows the original Mercator source.
bounds=j('satellite-acquisition')['grid']['bounds'];step=(bounds[2]-bounds[0])/1024
R0,R1,C0,C1=532,648,428,560;sub=8
axisR=np.arange(R0,R1+1/sub,1/sub,dtype=np.float32);axisC=np.arange(C0,C1+1/sub,1/sub,dtype=np.float32);CC,RR=np.meshgrid(axisC,axisR)
half=.5/sub;box=(bounds[0]+(C0+.5-half)*step,bounds[3]-(R1+.5+half)*step,bounds[0]+(C1+.5+half)*step,bounds[3]-(R0+.5-half)*step)
warp=gdal.Warp('',mem,format='MEM',dstSRS='EPSG:3857',outputBounds=box,width=len(axisC),height=len(axisR),resampleAlg='bilinear',srcNodata=-999,dstNodata=-999)
hist=warp.ReadAsArray();known=np.isfinite(hist)&(hist>5000)&(hist<9000);base=current(RR,CC)
# Correct only a robust empirical vertical offset on steep terrain where
# historic/modern elevations coarsely agree. This is NOT a vertical datum conversion,
# source-stability proof or inference of modern glacier shape.
native=np.zeros_like(known);native[::sub,::sub]=True
gy,gx=np.gradient(base,s/sub);grad=np.hypot(gx,gy)
resid=hist-base
eligible=known&native&(grad>.65)&(np.abs(resid)<125)
rng=np.random.default_rng(16016);train=rng.random(known.shape)>.2;ref=eligible&train;test=eligible&~train
offset=float(np.median(resid[ref]));adj=hist-offset
# Fade across unknown support and source boundary. Surface dates differ; this
# is a historical scene with modern broad context, not the current default.
distance=distance_transform_edt(known)*(s/sub);fade=np.clip(distance/200,0,1);fade=fade*fade*(3-2*fade)
Y=np.where(known,base+(adj-base)*fade,base)
# Exact perimeter of the selected modern-context grid.
Y[0]=base[0];Y[-1]=base[-1];Y[:,0]=base[:,0];Y[:,-1]=base[:,-1]
# Independent native historical data, sampled between retained mesh samples.
# Compare current coarse source to historic 4.218m interpolation, only with
# full interior support. Same historical source comparison, not absolute survey.
rng=np.random.default_rng(116016);n=20000;u=rng.uniform(0,src.RasterXSize-1,n);v=rng.uniform(0,src.RasterYSize-1,n)
from osgeo import osr
ss=osr.SpatialReference();ss.ImportFromWkt(src.GetProjection());tt=osr.SpatialReference();tt.ImportFromEPSG(3857);ss.SetAxisMappingStrategy(0);tt.SetAxisMappingStrategy(0);trans=osr.CoordinateTransformation(ss,tt)
gt=src.GetGeoTransform();pts=np.array(trans.TransformPoints(list(zip(gt[0]+gt[1]*(u+.5),gt[3]+gt[5]*(v+.5)))))[:,:2]
cc=(pts[:,0]-bounds[0])/step-.5;rr=(bounds[3]-pts[:,1])/step-.5
vi=np.floor(v+.5).astype(int);ui=np.floor(u+.5).astype(int);truth=h[vi,ui]-offset;uu=(cc-C0)*sub;vv=(rr-R0)*sub
support=map_coordinates(fade,[vv,uu],order=1,mode='nearest')>.999
use=valid[vi,ui]&support
val4=map_coordinates(Y,[vv,uu],order=1,mode='nearest');val33=map_coordinates(Y[::sub,::sub],[vv/sub,uu/sub],order=1,mode='nearest')
def stats(a):return {'MAE_m':float(np.mean(np.abs(a))), 'median_abs_m':float(np.median(np.abs(a))), 'p95_abs_m':float(np.percentile(np.abs(a),95))}
# Viewpoint on a common coarse vertex, visual only; no accessible location claim.
# Choose modest local slope, interior support and elevation below surrounding peaks.
cent=(RR>579)&(RR<630)&(CC>446)&(CC<505)&native&(fade>.999)&(grad<.24)
iy,ix=np.where(cent);score=(RR[iy,ix]-606)**2+(CC[iy,ix]-473)**2+.0003*(Y[iy,ix]-6520)**2
k=np.argmin(score);r=float(RR[iy[k],ix[k]]);c=float(CC[iy[k],ix[k]])
# Snapshot reproducible packed geometry input at 1/8 cell. This is a derived,
# 4.218m interpolated mesh from the 2m source, not source-native vertex spacing.
raw=np.round((Y-5000)*8).astype('<i2').tobytes()
asset={'R0':R0,'R1':R1,'C0':C0,'C1':C1,'sub':sub,'width':len(axisC),'height':len(axisR),'height_offset_m':5000,'height_scale_m':.125,'sha256':hashlib.sha256(raw).hexdigest(),'b64':base64.b64encode(raw).decode(),'camera_grid':[r,c]}
(d/'historic-terrain-study.json').write_text(json.dumps(asset,separators=(',',':'))+'\n')
# Preserve the exact native valid/invalid classification plus the common
# regional support and quantized blend weights for later visual audit.
def support_pack(x):
 b=np.ascontiguousarray(x).tobytes();return {'sha256':hashlib.sha256(b).hexdigest(),'b64_gzip':base64.b64encode(gzip.compress(b,mtime=0)).decode()}
sup={'source_shape':list(valid.shape),'mesh_shape':list(known.shape),'source_valid_bits':support_pack(np.packbits(valid.reshape(-1))),'mesh_valid_bits':support_pack(np.packbits(known.reshape(-1))),'mesh_fade_byte':support_pack(np.round(fade*255).astype(np.uint8)),'source_valid_count':int(valid.sum()),'mesh_valid_count':int(known.sum()),'encoding':'row-major np.packbits high bit first, gzip; blend quantized to 8bit for diagnostic only'}
(d/'historic-terrain-support.json').write_text(json.dumps(sup,separators=(',',':'))+'\n')

rep={'doi':'https://doi.org/10.5281/zenodo.7529395','author':'Owen King','license':'CC BY 4.0','scan_year':1984,'source_md5':hashlib.md5(p.read_bytes()).hexdigest(),'source_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'source_shape':[src.RasterXSize,src.RasterYSize],'source_spacing_m':[gt[1],abs(gt[5])],'source_valid_count':int(valid.sum()),'source_invalid_count':int((~valid).sum()),'mesh_interval_m':s/sub,'mesh_grid_shape':[len(axisC),len(axisR)],'historical_full_support_pixels':int((fade>.999).sum()),'alignment_offset_m':offset,'empirical_steep_alignment_proxy':{'train_count':int(ref.sum()),'test_count':int(test.sum()),'before':stats(resid[test]),'after':stats(resid[test]-offset)},'interpolation_holdout':{'count':int(use.sum()),'historic_33m':stats(val33[use]-truth[use]),'historic_4m':stats(val4[use]-truth[use])},'exact_prequantization_perimeter_max_error_m':float(np.max(np.abs(np.r_[Y[0]-base[0],Y[-1]-base[-1],Y[:,0]-base[:,0],Y[:,-1]-base[:,-1]]))),'limits':'Historic 1984 surface with current broader terrain context and 200m fade. Empirical datum alignment is not vertical datum conversion; steep agreement is only a proxy, not confirmed stable bedrock. Source fine details include stereo errors. No present-day surface, surveyed accessibility, route, or actual navigation information.'}
(d/'historic-terrain-study-report.json').write_text(json.dumps(rep,indent=2)+'\n')
print(json.dumps(rep,indent=2))
