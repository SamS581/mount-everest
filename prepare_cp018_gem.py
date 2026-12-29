#!/usr/bin/env python3
"""Conservative native GEM-15 Nepal-side rock surface patch; visual scenery only.
No modern glacier inferred, no survey/current condition, no real navigation.
"""
import json,base64,hashlib,math,gzip
from pathlib import Path
from osgeo import gdal
from pyproj import Transformer
from scipy.ndimage import map_coordinates,distance_transform_edt,convolve,gaussian_filter
import numpy as np
from PIL import Image,ImageDraw
gdal.UseExceptions();root=Path(__file__).parent;d=root/'data'
def j(n):return json.loads((d/(n+'.json')).read_text())
lod=j('lod-report');s=lod['step_m'];b=j('satellite-acquisition')['grid']['bounds'];ms=(b[2]-b[0])/1024;src=j('cp018-gem-acquisition')
prior=j('nuptse-dem');R0,R1,C0,C1=[prior[k] for k in ('R0','R1','C0','C1')];ps=prior['sub'];pw,ph=prior['width'],prior['height']
p=np.frombuffer(base64.b64decode(prior['b64']),np.uint8).reshape(ph,pw,5)
oldH=np.ascontiguousarray(p[:,:,:2]).view('<u2').reshape(ph,pw)*prior['height_scale']+prior['height_offset']
def exact(c,r,grid,sub):
 u=np.clip((c-C0)*sub,0,grid.shape[1]-1-1e-6);v=np.clip((r-R0)*sub,0,grid.shape[0]-1-1e-6);i=u.astype(int);q=v.astype(int);f=u-i;g=v-q
 a,bb,cc,dd=grid[q,i],grid[q,i+1],grid[q+1,i],grid[q+1,i+1]
 return np.where(f+g<=1,a+(bb-a)*f+(cc-a)*g,dd+(cc-dd)*(1-f)+(bb-dd)*(1-g))
toMerc=Transformer.from_crs(32645,3857,always_xy=True);toUTM=Transformer.from_crs(3857,32645,always_xy=True)
def tocr(x,y):
 X,Y=toMerc.transform(x,y);return (X-b[0])/ms-.5,(b[3]-Y)/ms-.5
def toutm(c,r):return toUTM.transform(b[0]+(c+.5)*ms,b[3]-(r+.5)*ms)
A=[]
for f in src['items']:
 path=root/f['local_path'];assert hashlib.sha256(path.read_bytes()).hexdigest()==f['sha256']
 ds=gdal.Open(str(path));a=ds.ReadAsArray();gt=ds.GetGeoTransform();A.append((a,gt))
assert A[0][1]==A[1][1] and A[0][0].shape==A[1][0].shape
a,gt=A[0];n,_=A[1]
va=np.isfinite(a[0]);vn=np.isfinite(n[0]);both=va&vn
# Public tile overlap can be duplicated. Preserve source data and reject
# overlap disagreement >10m rather than inventing a bridge.
conflict=both&(np.abs(a[0]-n[0])>10)
Z=np.where(va,a[0],n[0]);Z=np.where(both&~conflict,(a[0]+n[0])*.5,Z);V=(va|vn)&~conflict&np.isfinite(Z)&(Z>4500)&(Z<9000)
std=np.where(va,a[4],n[4]);spread=np.where(va,a[3]-a[1],n[3]-n[1]);V&=np.isfinite(std)&np.isfinite(spread)&(std>=0)&(spread>=0)&(spread<120)
ny,nx=Z.shape;UC,UR=np.meshgrid(np.arange(nx),np.arange(ny));X=gt[0]+(UC+.5)*15;Y=gt[3]-(UR+.5)*15;c,r=tocr(X,Y)
inside=(c>=C0)&(c<=C1)&(r>=R0)&(r<=R1)
priorZ=exact(c,r,oldH,ps)
# Conservative historical glacier inventory mask and autumn spectral proxy.
# They are not current terrain state; use only to avoid claiming modern ice.
def unpack(q):return np.frombuffer(base64.b64decode(q['b64']),np.uint8).reshape(q['height'],q['width'],3)/255.
g=unpack(j('glacier-context-material'));w=j('west-spectral-material');snow=unpack(w['mask'])
def context(arr,channel,c,r):
 u=(c-220)*512/240-.5;v=(r-410)*512/240-.5
 ok=(u>=0)&(u<511)&(v>=0)&(v<511)
 return np.where(ok,map_coordinates(arr[:,:,channel],[v,u],order=1,mode='nearest'),1.)
gl=context(g,0,c,r);debris=context(g,1,c,r);sn=context(snow,0,c,r);snc=context(snow,1,c,r)
rock=V&inside&(gl<.08)&(debris<.08)&(sn<.65)&(snc>.65)&(np.abs(Z-priorZ)<100)
# Frozen native 1/7 heldout index pattern BEFORE alignment and reconstruction.
hold=((UR+2*UC)%7==0)&rock;train=rock&~hold
assert train.sum()>500,'not enough conservative supported non-glacier source'
bias=float(np.median((Z-priorZ)[train]));print('train',int(train.sum()),'test',int(hold.sum()),'bias',bias,flush=True)
# Source and current Copernicus both EGM2008, prior local Mapzen alignment
# has an empirical shift; this robust fitted offset is not new datum conversion.
# Reject large post-alignment discrepancies and all source voids.
known=rock&(np.abs(Z-bias-priorZ)<80);train=known&~hold;test=known&hold
# No test sample height enters reconstructed surface: replace each with
# adjacent train values only, and keep invalid/non-glacier support boundaries.
kernel=np.array([[0.,1,0],[1,0,1],[0,1,0]])
den=convolve(train.astype(float),kernel,mode='constant');num=convolve(np.where(train,Z-bias,0),kernel,mode='constant')
filled=np.where(train,Z-bias,np.where(test& (den>1),num/np.maximum(den,1),np.nan))
valid=np.isfinite(filled);distance=distance_transform_edt(valid)*15
# Fine region: interpolated 8.44m mesh based on native 15m support. Invalid
# source areas stay at prior physical surface, taper 45m to avoid seams.
sub=4;CC,RR=np.meshgrid(np.arange(C0,C1+1/sub,1/sub),np.arange(R0,R1+1/sub,1/sub));PX,PY=toutm(CC,RR);u=(PX-gt[0])/15-.5;v=(gt[3]-PY)/15-.5
kk=map_coordinates(valid.astype(float),[v,u],order=1,mode='constant',cval=0);aa=map_coordinates(np.where(valid,filled,0),[v,u],order=1,mode='constant',cval=0)/np.maximum(kk,.001)
dd=map_coordinates(distance,[v,u],order=1,mode='constant',cval=0)
def sm(a,b,x):t=np.clip((x-a)/(b-a),0,1);return t*t*(3-2*t)
edge=sm(0,8,np.minimum.reduce([RR-R0,R1-RR,CC-C0,C1-CC]))
W=sm(15,60,dd)*sm(.98,1.,kk)*edge;P=exact(CC,RR,oldH,ps);z=P+W*np.clip(aa-P,-65,65)
# Maintain exact base perimeter from earlier source patch (shared JS edges);
# outside supported regions, prior source triangles are interpolated.
z[0]=P[0];z[-1]=P[-1];z[:,0]=P[:,0];z[:,-1]=P[:,-1]
pack=np.round((z-3000)*8).astype('<u2');real=pack.astype(float)/8+3000
gy,gx=np.gradient(real,s/sub);L=np.sqrt(1+gx*gx+gy*gy);NX=np.round(-gx/L*127).astype(np.int8);NZ=np.round(-gy/L*127).astype(np.int8)
# Preserve previous material normals and shade outside updated support.
oldx=p[:,:,2].view(np.int8).astype(float);oldz=p[:,:,3].view(np.int8).astype(float);oldsh=p[:,:,4].astype(float)
priorNx=exact(CC,RR,oldx,ps);priorNz=exact(CC,RR,oldz,ps);priorSh=exact(CC,RR,oldsh,ps)
nm=sm(0,.35,gaussian_filter(W,.7));NX=np.round((1-nm)*priorNx+nm*NX).astype(np.int8);NZ=np.round((1-nm)*priorNz+nm*NZ).astype(np.int8)
# Recompute geographic direct visibility only in supported new region.
sun=np.array(lod['sun_east_up_south']);H=sun[[0,2]]/np.linalg.norm(sun[[0,2]]);tan=sun[1]/np.linalg.norm(sun[[0,2]])
basep=j('lod-inner');bb=np.frombuffer(base64.b64decode(basep['b64']),np.uint8).reshape(513,513,5);base=np.ascontiguousarray(bb[:,:,:2]).view('<i2').reshape(513,513).astype(np.float32)
horizon=np.full(real.shape,-1.)
for t in np.geomspace(s/sub,6500,45):
 x=CC+H[0]*t/s;y=RR+H[1]*t/s;sel=(x>=C0)&(x<=C1)&(y>=R0)&(y<=R1)
 hv=np.where(sel,map_coordinates(real,[(y-R0)*sub,(x-C0)*sub],order=1,mode='nearest'),map_coordinates(base,[y-256,x-256],order=1,mode='nearest'))
 horizon=np.maximum(horizon,(hv-real-2)/t)
sh=np.round(np.clip((tan-horizon+.018)/.036,0,1)*255)
SH=np.round((1-nm)*priorSh+nm*sh).astype(np.uint8)
q=np.empty((*pack.shape,5),np.uint8);q[:,:,:2]=pack.view(np.uint8).reshape(*pack.shape,2);q[:,:,2]=NX.view(np.uint8);q[:,:,3]=NZ.view(np.uint8);q[:,:,4]=SH
raw=q.tobytes();out=dict(R0=R0,R1=R1,C0=C0,C1=C1,sub=sub,width=pack.shape[1],height=pack.shape[0],height_offset=3000,height_scale=.125,sha256=hashlib.sha256(raw).hexdigest(),b64=base64.b64encode(raw).decode())
(d/'nuptse-gem-dem.json').write_text(json.dumps(out,separators=(',',':'))+'\n')
def stats(e):return {'count':len(e),'MAE_m':float(np.mean(np.abs(e))),'median_abs_m':float(np.median(np.abs(e))),'p95_abs_m':float(np.percentile(np.abs(e),95))}
use=test&(den>1);c0,r0=c[use],r[use];truth=Z[use]-bias;w0=map_coordinates(W,[(r0-R0)*sub,(c0-C0)*sub],order=1,mode='nearest')
err0=priorZ[use]-truth;err1=exact(c0,r0,real,sub)-truth
strong=w0>.85;assert strong.sum()>20
rep={'source_native_m':15,'mesh_interval_m':s/sub,'source_crop_shape':[int(nx),int(ny)],'source_valid_combined':int(V.sum()),'source_both_tile_pixels':int(both.sum()),'source_overlap_conflicts_rejected':int(conflict.sum()),'conservative_non_glacier_source_count':int(rock.sum()),'train_native_count':int(train.sum()),'heldout_native_count':int(use.sum()),'empirical_prior_alignment_offset_m':bias,'selected_support_mesh_points':int((W>.001).sum()),'full_support_mesh_points':int((W>.999).sum()),'boundary_prequantization_delta_m':float(np.max(np.abs(np.r_[z[0]-P[0],z[-1]-P[-1],z[:,0]-P[:,0],z[:,-1]-P[:,-1]]))),'all_native_holdout_prior':stats(err0),'all_native_holdout_candidate':stats(err1),'strong_native_holdout_prior':stats(err0[strong]),'strong_native_holdout_candidate':stats(err1[strong]),'max_selected_change_m':float(np.max(np.abs(real-P))),'limits':'Derived experimental optical DSM, two dates not fixed, EGM2008 official. Robust offset to previous pre-aligned surface on conservative non-glacier source proxy is not new vertical datum conversion, direct measured bedrock confirmation, actual ice condition or navigation data. Source voids remain prior context. Same-source withheld native points measure interpolation only.'}
# Dated independent source overlap: historic 1984 surface only, never used
# to generate modern geometry. Evaluate valid non-glacier proxy only.
historic=root/'cp016-historical-dem-v2.tif'
if historic.exists() and hashlib.md5(historic.read_bytes()).hexdigest()=='a374ce38bc967b2b22d7533ce3515937':
 hh=gdal.Open(str(historic));hg=hh.GetGeoTransform();HA=hh.ReadAsArray();hv=np.isfinite(HA)&(HA>5000)&(HA<9000)
 hu=(X-hg[0])/hg[1]-.5;hr=(Y-hg[3])/hg[5]-.5
 hconf=map_coordinates(hv.astype(float),[hr,hu],order=1,mode='constant',cval=0)
 ht=map_coordinates(np.where(hv,HA,0),[hr,hu],order=1,mode='constant',cval=0)/np.maximum(hconf,.001)
 histtrain=train&(hconf>.999)&(np.abs(ht-priorZ)<100);histtest=use&(hconf>.999)&(np.abs(ht-priorZ)<100)
 if histtrain.sum()>=30 and histtest.sum()>=15:
  histbias=float(np.median((ht-priorZ)[histtrain]));hp=ht[histtest]-histbias;new=exact(c[histtest],r[histtest],real,sub)
  rep['dated_independent_1984_overlap']={'train_count':int(histtrain.sum()),'test_count':int(histtest.sum()),'empirical_1984_offset_m':histbias,'prior':stats(priorZ[histtest]-hp),'modern_candidate_vs_1984':stats(new-hp),'limit':'Different dated surface, not independent present-day truth or verified bedrock stability.'}
 else:rep['dated_independent_1984_overlap']={'train_count':int(histtrain.sum()),'test_count':int(histtest.sum()),'selection':'insufficient conservative overlap for meaningful independent dated comparison; do not claim stable bedrock validation'}
(d/'nuptse-gem-dem-report.json').write_text(json.dumps(rep,indent=2)+'\n');print(json.dumps(rep,indent=2))
def packgzip(a):
 raw=np.ascontiguousarray(a).tobytes();return {'sha256':hashlib.sha256(raw).hexdigest(),'b64_gzip':base64.b64encode(gzip.compress(raw,mtime=0)).decode()}
support={'native_shape':[ny,nx],'native_union_valid_bits':packgzip(np.packbits(V.ravel())),'native_non_glacier_bits':packgzip(np.packbits(rock.ravel())),'native_train_bits':packgzip(np.packbits(train.ravel())),'native_holdout_bits':packgzip(np.packbits(use.reshape(-1))),'mesh_shape':list(W.shape),'mesh_blend_byte':packgzip(np.round(W*255).astype(np.uint8)),'credit':'This dataset is produced by Google, CC BY 4.0; source-derived validity/support, historical glacier exclusion.'}
(d/'nuptse-gem-support.json').write_text(json.dumps(support,separators=(',',':'))+'\n')
# Source validity and actual terrain geometry difference, not artwork.
img=np.zeros((*W.shape,3),np.uint8);dif=np.clip((real-P)/55,-1,1);img[:,:,0]=np.uint8(np.maximum(dif,0)*220);img[:,:,2]=np.uint8(np.maximum(-dif,0)*220);img[:,:,1]=np.uint8(W*190)
im=Image.fromarray(img);im.thumbnail((700,700));outim=Image.new('RGB',(im.width,im.height+36),(16,22,27));outim.paste(im,(0,36));dr=ImageDraw.Draw(outim);dr.text((5,4),'GEM-15 conservative source support (green), signed height change (red/blue)',fill='white');dr.text((5,20),'This dataset is produced by Google. CC BY 4.0. Modified geographic source.',fill='white');outim.save(root/'proof/CP018-gem-source-support.jpg',quality=91)
