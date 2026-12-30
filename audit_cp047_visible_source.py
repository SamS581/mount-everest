#!/usr/bin/env /usr/bin/python3
"""Depth-tested actual visible source comparison. Data selection uses two
non-translated scenes before the translations, no RGB or access claims."""
from pathlib import Path
import hashlib,json,binascii,numpy as np
from PIL import Image,ImageDraw
from osgeo import gdal
from pyproj import Transformer
from scipy.ndimage import map_coordinates,gaussian_filter
p=Path(__file__).parent;d=p/'data';gdal.UseExceptions()
# Never label Copernicus infill as native 8m.
sources=[]
for pref,meta in [('cp032-full-','cp032-'),('cp040-adjacent-','cp040-adjacent-')]:
 ds=[]
 for k in ['dem','aux']:
  f=d/f'{pref}{k}.tif';r=json.load(open(d/f'{meta}{k}-range-verification.json'));b=f.read_bytes();assert hashlib.sha256(b).hexdigest()==r['retrieved_member_sha256'] and (binascii.crc32(b)&0xffffffff)==r['verified_zip_crc32'];ds.append(gdal.Open(str(f)))
 H=ds[0].ReadAsArray();A=ds[1].ReadAsArray();valid=(A[0]==1)&(A[1]>0)&(A[1]<=100)&np.isfinite(H)&(H>4000)&(H<9000)
 sources.append((ds[0].GetGeoTransform(),np.where(valid,H,0.).astype(np.float32),valid.astype(np.float32),np.where(valid,A[1],0).astype(np.float32)/10.))
# Existing optional selected native source footprints conservatively excluded,
# including all their gaps, to focus genuinely uncovered broad landform.
prior=[]
for f in ['cp032-nepaldtm-dem.tif','cp034-pleiades-2017-crop.tif','cp040-summit-native-dem.tif','cp043-native-dem.tif','cp045-near-dem.tif']:
 D=gdal.Open(str(d/f));g=D.GetGeoTransform();prior.append((g[0],g[3]+D.RasterYSize*g[5],g[0]+D.RasterXSize*g[1],g[3],f))
B=json.load(open(d/'satellite-acquisition.json'))['grid']['bounds'];L=json.load(open(d/'lod-report.json'));s=L['step_m'];o=L['origin_px'];m=(B[2]-B[0])/1024;tf=Transformer.from_crs(3857,32645,always_xy=True);inv=Transformer.from_crs(32645,3857,always_xy=True);off=-json.load(open(d/'cp032-source-audit.json'))['stable_source_proxy_training']['median_m']
cam=json.load(open(d/'cp045-harmonic-eye-report.json'))['views'];allv=[];reports=[];hashes={}
def decode(path):
 A=np.asarray(Image.open(path),dtype=np.uint32);N=(A[:,:,0]<<16)|(A[:,:,1]<<8)|A[:,:,2];return N.astype(float)/16-200000,N>0
for i,Q in enumerate(cam,1):
 coords=[];masks=[]
 for ax in ['x','y','z']:
  f=p/f'egl-cp047-world-{ax}-view-{i}.png';hashes[f.name]=hashlib.sha256(f.read_bytes()).hexdigest();A,M=decode(f);coords.append(A);masks.append(M)
 x,y,z=coords;assert np.array_equal(masks[0],masks[1]) and np.array_equal(masks[0],masks[2]);M=masks[0]
 # Independent per-pixel reprojection of decoded actual 3D hits (does not
 # compare real photography). Quantization <=0.0625m world components.
 yaw,pitch=Q['yaw'],Q['pitch'];F=np.array([np.sin(yaw)*np.cos(pitch),np.sin(pitch),-np.cos(yaw)*np.cos(pitch)]);R=np.cross(F,[0,1,0]);R/=np.linalg.norm(R);U=np.cross(R,F);t=np.tan(np.deg2rad(25));H,W=M.shape;C=np.stack([x-Q['x'],y-Q['eye'],z-Q['z']],-1);depth=C@F
 px=(C@R/(W/H*t*np.maximum(depth,.001))+1)*W/2-.5;py=(1-C@U/(t*np.maximum(depth,.001)))*H/2-.5;rr,cc=np.indices(M.shape);err=np.hypot(px-cc,py-rr)
 valid_far=M&(depth>500);assert np.percentile(err[valid_far],95)<.30
 E,N=tf.transform(B[0]+(x/s+o+.5)*m,B[3]-(z/s+o+.5)*m)
 source=np.zeros(M.shape,float);S=np.zeros_like(M);unc=np.zeros(M.shape,float)
 for g,V,K,J in sources:
  ii=(E-g[0])/8-.5;jj=(N-g[3])/-8-.5;v=map_coordinates(K,[jj,ii],order=1,mode='constant',cval=0);ok=M&(v>.99999)
  h=map_coordinates(V,[jj,ii],order=1,mode='constant',cval=0);j=map_coordinates(J,[jj,ii],order=1,mode='constant',cval=0);source[ok]=h[ok]+off;unc[ok]=j[ok];S|=ok
 P=np.zeros_like(M)
 for x0,z0,x1,z1,_ in prior:P|=(E>=x0)&(E<=x1)&(N>=z0)&(N<=z1)
 residual=source-(y+5000);eligible=M&S&~P&(depth>400)&(depth<8500)
 V={'E':E,'N':N,'eligible':eligible,'residual':residual,'unc':unc,'depth':depth,'known':P,'payload':M,'source':S};allv.append(V)
 e=abs(residual[eligible])
 reports.append({'view':i,'actual_terrain_pixels':int(M.sum()),'actual_mid_far_terrain_pixels':int((M&(depth>400)&(depth<8500)).sum()),'actual_qualified_source_pixels':int((M&S).sum()),'uncovered_mid_far_qualified_source_pixels':int(eligible.sum()),'uncovered_abs_relative_height_difference_quantiles_m':np.percentile(e,[25,50,90,99]).tolist() if e.size else [],'encoded_reprojection_p95_px_over_500m':float(np.percentile(err[valid_far],95))})
 # actual source overlay, not a generated photoreal image; source depth
 # mask and residual coded over actual unchanged render for diagnosis.
 actual=np.asarray(Image.open(p/f'egl-cp045-harmonic-reanchored-view-{i}.png')).astype(float);O=actual*.40
 O[P&M]=.45*actual[P&M]+.55*np.array([72,165,226])
 O[eligible]=.45*actual[eligible]+.55*np.array([238,144,51])
 severe=eligible&(abs(residual)>30);O[severe]=.35*actual[severe]+.65*np.array([220,48,80])
 Image.fromarray(np.uint8(np.clip(O,0,255))).save(p/f'cp047-source-overlay-view-{i}.png')
# Predeclared 1600m box step 800m; two canonical views rank, two independent
# translations report coverage (not independent source or absolute accuracy).
# Keep unchanged existing native crops as protected regions. Score by number
# of visible uncovered pixels with meaningful discrepancy beyond author error,
# cap residual weight 60m so no huge outliers dominate.
rank=[]
for E0 in np.arange(480800,503200,800):
 for N0 in np.arange(3072800,3120000,800):
  scores=[];counts=[];med=[]
  for j in [0,3]:
   v=allv[j];m0=v['eligible']&(abs(v['E']-E0)<800)&(abs(v['N']-N0)<800)
   C=abs(v['residual'][m0]);U=v['unc'][m0]
   counts.append(int(m0.sum()));med.append(float(np.median(C)) if C.size else 0.);scores.append(float(np.sum(np.clip(C-np.maximum(U,10.),0,60))))
  if sum(counts)<500:continue
  rank.append((sum(scores),E0,N0,counts,med))
rank.sort(reverse=True);assert rank
score,E0,N0,counts,med=rank[0];hold=[]
for j in [1,2]:
 v=allv[j];sel=v['eligible']&(abs(v['E']-E0)<800)&(abs(v['N']-N0)<800);hold.append({'view':j+1,'actual_candidate_source_pixels':int(sel.sum()),'abs_relative_source_diff_quantiles_m':np.percentile(abs(v['residual'][sel]),[25,50,90,99]).tolist() if sel.any() else []})
R={'scope':'Actual depth-tested source coverage, old model vs relative registered 8m source; NOT real accuracy or current ground/access. Source native 2002–16 separate from old coarse/different dates; high residual can be real temporal or product differences.','fixed_reference':'CP045 reanchored actual poses; 24-bit coordinates quantized 0.0625m, sky/nonterrain black','past_source_rectangles_excluded':prior,'frozen_ranking':'1600m candidate crop, 800m center grid, rank actual depth-tested prior-source-uncovered native source1 pixels (>400m,<8500m), two canonical views (main-facing candidate gate had no qualifying box; turned view retained as distinct scene using predeclared translated turn companions), sum clipped abs difference above max(author expected error,10m) to 60m; no rendered RGB. Two translations withheld from crop ranking.','view_reports':reports,'ranked_candidate_count':len(rank),'selected':{'center_utm':[float(E0),float(N0)],'training_pixel_count':counts,'training_median_abs_diff':med,'rank_score':score,'held_translated':hold},'top5':[{'score':x[0],'center_utm':[float(x[1]),float(x[2])],'counts':x[3],'median_abs':x[4]} for x in rank[:5]],'actual_coordinate_raw_sha256':hashes}
(d/'cp047-visible-source-audit.json').write_text(json.dumps(R,indent=2)+'\n');print(json.dumps({k:v for k,v in R.items() if k!='actual_coordinate_raw_sha256'},indent=2))
