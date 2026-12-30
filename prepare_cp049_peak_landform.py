#!/usr/bin/env /usr/bin/python3
"""Native dated source selected by high-peak visible source audit; verify
common-bandwidth relative model consistency before any refinement."""
from pathlib import Path
import json,hashlib,binascii,numpy as np
from osgeo import gdal
from scipy.ndimage import gaussian_filter
from scipy.spatial import cKDTree
from pyproj import Transformer
p=Path(__file__).parent;d=p/'data';gdal.UseExceptions();q=json.load(open(d/'cp049-peak-visible-source-audit.json'));E,N=q['selected']['center_utm'];w=300
ds=[]
for k in ['dem','aux']:
 f=d/f'cp040-adjacent-{k}.tif';meta=json.load(open(d/f'cp040-adjacent-{k}-range-verification.json'));raw=f.read_bytes();assert hashlib.sha256(raw).hexdigest()==meta['retrieved_member_sha256'] and (binascii.crc32(raw)&0xffffffff)==meta['verified_zip_crc32'];ds.append(gdal.Open(str(f)))
gt=ds[0].GetGeoTransform();c=int((E-1200-gt[0])/8);r=int((gt[3]-N-1200)/8);assert 0<=c<c+w<=3000 and 0<=r<r+w<=3000
H=ds[0].ReadAsArray(c,r,w,w);A=ds[1].ReadAsArray(c,r,w,w);g=(gt[0]+c*8,8,0,gt[3]-r*8,0,-8)
ok=(A[0]==1)&(A[1]>0)&(A[1]<=100)&np.isfinite(H)&(H>4000)&(H<9000)
e,n=np.meshgrid(g[0]+(np.arange(w)+.5)*8,g[3]-(np.arange(w)+.5)*8);protected=np.zeros(ok.shape,bool)
for x0,y0,x1,y1,f in q['past_source_rectangles_excluded']:protected|=(e>=x0)&(e<=x1)&(n>=y0)&(n<=y1)
eligible=ok&~protected
B=json.load(open(d/'satellite-acquisition.json'))['grid']['bounds'];L=json.load(open(d/'lod-report.json'));s=L['step_m'];o=L['origin_px'];m=(B[2]-B[0])/1024;tf=Transformer.from_crs(32645,3857,always_xy=True);X,Y=tf.transform(e,n);x=(X-B[0])/m*s-(o+.5)*s;z=(B[3]-Y)/m*s-(o+.5)*s
V=np.fromfile(p/'cp047-turned-vb.bin','<f4').reshape(-1,8);F=np.fromfile(p/'cp047-turned-idx.bin','<u4').reshape(-1,3);C=np.fromfile(p/'cp047-turned-color.bin','u1').reshape(-1,4);mask=(V[:,7]==0)&(C[:,3]==0)&(V[:,0]>=x.min()-100)&(V[:,0]<=x.max()+100)&(V[:,2]>=z.min()-100)&(V[:,2]<=z.max()+100);T=V[F[mask[F].all(1)],:3].astype(float);tree=cKDTree(T[:,:,[0,2]].mean(1))
q0=np.stack([x.ravel(),z.ravel()],-1);old=np.zeros(len(q0));support=np.zeros(len(q0),bool)
for k in range(0,len(q0),512):
 pts=q0[k:k+512];_,idx=tree.query(pts,k=32);tr=T[idx];A0=tr[:,:,0,[0,2]];ab=tr[:,:,1,[0,2]]-A0;ac=tr[:,:,2,[0,2]]-A0;u=pts[:,None,:]-A0;det=ab[:,:,0]*ac[:,:,1]-ab[:,:,1]*ac[:,:,0];det=np.where(abs(det)<1e-10,1e-10,det);a=(u[:,:,0]*ac[:,:,1]-u[:,:,1]*ac[:,:,0])/det;b=(ab[:,:,0]*u[:,:,1]-ab[:,:,1]*u[:,:,0])/det;hit=(a>=-1e-7)&(b>=-1e-7)&(a+b<=1+1e-7);v=hit.any(1);h=tr[:,:,0,1]+a*(tr[:,:,1,1]-tr[:,:,0,1])+b*(tr[:,:,2,1]-tr[:,:,0,1]);old[k:k+len(pts)]=np.sum(np.where(hit,h,0),axis=1)/np.maximum(1,hit.sum(1))+5000;support[k:k+len(pts)]=v
old=old.reshape(H.shape);support=support.reshape(H.shape)
off=-json.load(open(d/'cp032-source-audit.json'))['stable_source_proxy_training']['median_m'];M=eligible&support
def smooth(a):return gaussian_filter(np.where(M,a,0.),1.5)/np.maximum(gaussian_filter(M.astype(float),1.5),.001)
clear=M&(gaussian_filter(M.astype(float),1.5)>.99);a=smooth(H+off);b=smooth(old);delta=a[clear]-b[clear];rawdelta=H[M]+off-old[M]
report={'scope':'Dated 2002–16 HMA stereo, fixed relative model registration check at same locations and common bandwidth; not ground survey/actual summit/current access.','source_license':'CC BY 4.0 NepalDTM https://doi.org/10.5281/zenodo.24483836','source_crop_shape':[w,w],'crop_geotransform':g,'native_source_m':8,'qualified_source_cells':int(ok.sum()),'qualified_fraction':float(ok.mean()),'unprotected_cells':int((~protected).sum()),'unprotected_qualified_cells':int(eligible.sum()),'unprotected_qualified_fraction':float(ok[~protected].mean()),'actual_old_mesh_supported_native_cells':int(M.sum()),'relative_common_bandwidth':{'count':int(clear.sum()),'correlation':float(np.corrcoef(a[clear],b[clear])[0,1]),'median_m':float(np.median(delta)),'MAE_m':float(np.mean(abs(delta))),'p90_abs_m':float(np.percentile(abs(delta),90)),'p95_abs_m':float(np.percentile(abs(delta),95))},'native_abs_diff_quantiles_m':np.percentile(abs(rawdelta),[25,50,90,95,99]).tolist(),'raw_eligible_abs_difference_at_most_140m_fraction':float(np.mean(abs(rawdelta)<=140)),'source_expected_error_max_m':10,'scene_fixed_offset_m':off}
assert report['unprotected_qualified_fraction']>.8 and report['relative_common_bandwidth']['correlation']>.97 and report['relative_common_bandwidth']['p90_abs_m']<140 and report['raw_eligible_abs_difference_at_most_140m_fraction']>.90,report
def save(name,a,dtype):
 f=d/name;out=gdal.GetDriverByName('GTiff').Create(str(f),w,w,1 if a.ndim==2 else len(a),dtype,options=['COMPRESS=DEFLATE','PREDICTOR=2','TILED=YES']);out.SetGeoTransform(g);out.SetProjection(ds[0].GetProjection())
 for i,b in enumerate(a[None] if a.ndim==2 else a):out.GetRasterBand(i+1).WriteArray(b)
 out=None;assert np.array_equal(gdal.Open(str(f)).ReadAsArray(),a);return hashlib.sha256(f.read_bytes()).hexdigest()
report['source_crop_checksums']={'dem':save('cp049-landform-dem.tif',H,gdal.GDT_Float32),'aux':save('cp049-landform-aux.tif',A,gdal.GDT_Byte)}
(d/'cp049-landform-source-report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
