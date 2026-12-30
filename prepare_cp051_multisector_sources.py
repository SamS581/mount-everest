#!/usr/bin/env /usr/bin/python3
"""Complementary native dated source crops qualified against old exact
actual model independently of the visibility rank. No actual route/access."""
from pathlib import Path
import json,hashlib,binascii,numpy as np
from osgeo import gdal
from scipy.ndimage import gaussian_filter
from scipy.spatial import cKDTree
from pyproj import Transformer
p=Path(__file__).parent;d=p/'data';gdal.UseExceptions();q=json.load(open(d/'cp051-multisector-visible-audit.json'))
sources={}
for tag,pref,meta in [('north','cp032-full-','cp032-'),('south','cp040-adjacent-','cp040-adjacent-')]:
 D=[]
 for k in ['dem','aux']:
  f=d/f'{pref}{k}.tif';r=json.load(open(d/f'{meta}{k}-range-verification.json'));b=f.read_bytes();assert hashlib.sha256(b).hexdigest()==r['retrieved_member_sha256'] and (binascii.crc32(b)&0xffffffff)==r['verified_zip_crc32'];D.append(gdal.Open(str(f)))
 sources[tag]=D
n,s=sources['north'],sources['south'];gt=n[0].GetGeoTransform();sg=s[0].GetGeoTransform();assert gt[0]==sg[0] and gt[3]-3000*8==sg[3] and gt[1]==sg[1]==8 and gt[5]==sg[5]==-8
B=json.load(open(d/'satellite-acquisition.json'))['grid']['bounds'];L=json.load(open(d/'lod-report.json'));st=L['step_m'];o=L['origin_px'];m=(B[2]-B[0])/1024;tf=Transformer.from_crs(32645,3857,always_xy=True)
V=np.fromfile(p/'cp049-landform-vb.bin','<f4').reshape(-1,8);F=np.fromfile(p/'cp049-landform-idx.bin','<u4').reshape(-1,3);C=np.fromfile(p/'cp049-landform-color.bin','u1').reshape(-1,4)
offset=-json.load(open(d/'cp032-source-audit.json'))['stable_source_proxy_training']['median_m']
def read(i,c,r,w):
 if r+w<=3000:return n[i].ReadAsArray(c,r,w,w)
 if r>=3000:return s[i].ReadAsArray(c,r-3000,w,w)
 return np.concatenate([n[i].ReadAsArray(c,r,w,3000-r),s[i].ReadAsArray(c,0,w,r+w-3000)],axis=-2)
def save(name,a,dtype,w,g):
 f=d/name;out=gdal.GetDriverByName('GTiff').Create(str(f),w,w,1 if a.ndim==2 else len(a),dtype,options=['COMPRESS=DEFLATE','PREDICTOR=2','TILED=YES']);out.SetGeoTransform(g);out.SetProjection(n[0].GetProjection())
 for i,b in enumerate(a[None] if a.ndim==2 else a):out.GetRasterBand(i+1).WriteArray(b)
 out=None;assert np.array_equal(gdal.Open(str(f)).ReadAsArray(),a);return hashlib.sha256(f.read_bytes()).hexdigest()
def test(box):
 E,N=box['center_utm'];w=300;c=int((E-1200-gt[0])/8);r=int((gt[3]-N-1200)/8)
 if not (0<=c<c+w<=3000 and 0<=r<r+w<=6000):return {'status':'source bounds incomplete'},None
 H=read(0,c,r,w);A=read(1,c,r,w);g=(gt[0]+c*8,8,0,gt[3]-r*8,0,-8);ok=(A[0]==1)&(A[1]>0)&(A[1]<=100)&np.isfinite(H)&(H>4000)&(H<9000)
 e,n0=np.meshgrid(g[0]+(np.arange(w)+.5)*8,g[3]-(np.arange(w)+.5)*8);protect=np.zeros(ok.shape,bool)
 for x0,y0,x1,y1,_ in q['past_source_rectangles_excluded']:protect|=(e>=x0)&(e<=x1)&(n0>=y0)&(n0<=y1)
 eligible=ok&~protect
 if eligible.sum()<20000 or ok[~protect].mean()<.80:return {'status':'insufficient qualified source','unprotected_qualified_cells':int(eligible.sum()),'unprotected_qualified_fraction':float(ok[~protect].mean())},None
 X,Y=tf.transform(e,n0);x=(X-B[0])/m*st-(o+.5)*st;z=(B[3]-Y)/m*st-(o+.5)*st;mask=(V[:,7]==0)&(C[:,3]==0)&(V[:,0]>=x.min()-100)&(V[:,0]<=x.max()+100)&(V[:,2]>=z.min()-100)&(V[:,2]<=z.max()+100)
 T=V[F[mask[F].all(1)],:3].astype(float);tree=cKDTree(T[:,:,[0,2]].mean(1));pts0=np.stack([x.ravel(),z.ravel()],-1);old=np.zeros(len(pts0));support=np.zeros(len(pts0),bool)
 for k in range(0,len(pts0),512):
  pts=pts0[k:k+512];_,idx=tree.query(pts,k=32);tr=T[idx];A0=tr[:,:,0,[0,2]];ab=tr[:,:,1,[0,2]]-A0;ac=tr[:,:,2,[0,2]]-A0;u=pts[:,None,:]-A0;det=ab[:,:,0]*ac[:,:,1]-ab[:,:,1]*ac[:,:,0];det=np.where(abs(det)<1e-10,1e-10,det);a=(u[:,:,0]*ac[:,:,1]-u[:,:,1]*ac[:,:,0])/det;b=(ab[:,:,0]*u[:,:,1]-ab[:,:,1]*u[:,:,0])/det;hit=(a>=-1e-7)&(b>=-1e-7)&(a+b<=1+1e-7);v=hit.any(1);h=tr[:,:,0,1]+a*(tr[:,:,1,1]-tr[:,:,0,1])+b*(tr[:,:,2,1]-tr[:,:,0,1]);old[k:k+len(pts)]=np.sum(np.where(hit,h,0),axis=1)/np.maximum(1,hit.sum(1))+5000;support[k:k+len(pts)]=v
 old=old.reshape(H.shape);support=support.reshape(H.shape);M=eligible&support
 def smooth(a):return gaussian_filter(np.where(M,a,0.),1.5)/np.maximum(gaussian_filter(M.astype(float),1.5),.001)
 clear=M&(gaussian_filter(M.astype(float),1.5)>.99);a=smooth(H+offset);b=smooth(old);delta=a[clear]-b[clear];raw=H[M]+offset-old[M]
 rep={'status':'candidate','crop_geotransform':g,'qualified_source_cells':int(ok.sum()),'unprotected_qualified_cells':int(eligible.sum()),'unprotected_qualified_fraction':float(ok[~protect].mean()),'actual_old_mesh_supported_native_cells':int(M.sum()),'relative_common_bandwidth':{'count':int(clear.sum()),'correlation':float(np.corrcoef(a[clear],b[clear])[0,1]),'median_m':float(np.median(delta)),'MAE_m':float(np.mean(abs(delta))),'p90_abs_m':float(np.percentile(abs(delta),90)),'p95_abs_m':float(np.percentile(abs(delta),95))},'native_abs_diff_quantiles_m':np.percentile(abs(raw),[25,50,90,95,99]).tolist(),'raw_eligible_abs_difference_at_most_140m_fraction':float(np.mean(abs(raw)<=140)),'scene_fixed_offset_m':offset,'source_expected_error_max_m':10}
 passed=rep['relative_common_bandwidth']['correlation']>.97 and abs(rep['relative_common_bandwidth']['median_m'])<40 and rep['relative_common_bandwidth']['p90_abs_m']<140 and rep['raw_eligible_abs_difference_at_most_140m_fraction']>.90
 rep['status']='qualified' if passed else 'rejected relative cross-source consistency'
 return rep,(H,A,w,g) if passed else None
selected=[];attempts=[]
# At most first three ranked boxes in each distinct cardinal sector. 
# Dominant visible sector count threshold frozen in source audit (>=10k).
# Non-overlap of accepted new boxes, preserve older source rectangles.
for k in ['1','2','3','4']:
 for box in q['sector_candidates'][k][:3]:
  E,N=box['center_utm']
  if any(abs(E-t['center_utm'][0])<2400 and abs(N-t['center_utm'][1])<2400 for t in selected):continue
  result,src=test(box);rec=dict(box,sector=int(k),qualification=result);attempts.append(rec);print(k,box['center_utm'],result['status'],flush=True)
  if src is None:continue
  H,A,w,g=src;tag=f'sector{k}';result['source_crop_checksums']={'dem':save(f'cp051-{tag}-dem.tif',H,gdal.GDT_Float32,w,g),'aux':save(f'cp051-{tag}-aux.tif',A,gdal.GDT_Byte,w,g)}
  selected.append(dict(rec,tag=tag));break
assert len(selected)>=2,'not enough coherent complementary source regions'
r={'scope':'Actual source-visible rank complementary fixed cardinal boxes, native 8m dated author adjusted 2002–16 HMA source. Relative cross-source consistency only, no current/summit/access.','source_license':'CC BY 4.0 https://doi.org/10.5281/zenodo.24483836','selection':'One accepted nonoverlapping box per dominant sector, at most first three ranked candidates per sector, source class1 quality and same-location common bandwidth correlation>.97, median abs<40m, p90<140m, >=90% raw discrepancies <=140m, >=80% unprotected qualified. No rendered image RGB used.','candidate_attempts':attempts,'selected':selected}
(d/'cp051-multisector-source-report.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2))
