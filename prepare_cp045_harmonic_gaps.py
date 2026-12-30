#!/usr/bin/env /usr/bin/python3
"""Bounded harmonic interpolation into enclosed small voids, original native
samples exactly preserved. Inferred gap heights are NOT measured terrain."""
from pathlib import Path
import numpy as np,json,hashlib
from osgeo import gdal
from scipy.ndimage import label,distance_transform_edt
from scipy.sparse import lil_matrix
from scipy.sparse.linalg import spsolve
p=Path(__file__).parent;d=p/'data';D=gdal.Open(str(d/'cp045-near-dem.tif'));H=D.ReadAsArray();A=gdal.Open(str(d/'cp045-near-aux.tif')).ReadAsArray();M=(A[0]==1)&(A[1]>0)&(A[1]<=100)&np.isfinite(H)&(H>4000)&(H<9000)
def harmonic(H0,missing):
 r,c=np.where(missing);n=len(r);lookup=np.full(H0.shape,-1,np.int32);lookup[r,c]=np.arange(n);K=lil_matrix((n,n));b=np.zeros(n)
 for i,(y,x) in enumerate(zip(r,c)):
  K[i,i]=4.
  for Y,X in [(y-1,x),(y+1,x),(y,x-1),(y,x+1)]:
   assert 0<=Y<H0.shape[0] and 0<=X<H0.shape[1]
   j=lookup[Y,X]
   if j>=0:K[i,j]=-1.
   else:b[i]+=H0[Y,X]
 x=spsolve(K.tocsr(),b);assert np.isfinite(x).all()
 return x
lab,n=label(~M);gapdist=distance_transform_edt(~M)*8
filled=np.zeros_like(M);result=H.copy();components=[]
for i in range(1,n+1):
 m=lab==i;r,c=np.where(m)
 if (r==0).any() or (c==0).any() or (r==H.shape[0]-1).any() or (c==H.shape[1]-1).any() or gapdist[m].max()>24:continue
 z=harmonic(H,m);result[m]=z.astype(H.dtype);filled|=m
 # Discrete harmonic interpolation maximum principle.
 from scipy.ndimage import binary_dilation
 boundary=binary_dilation(m)&~m;lo,hi=float(H[boundary].min()),float(H[boundary].max());assert z.min()>=lo-1e-6 and z.max()<=hi+1e-6
 components.append({'cells':int(m.sum()),'max_distance_to_qualified_m':float(gapdist[m].max()),'boundary_minmax_m':[lo,hi],'fill_minmax_m':[float(z.min()),float(z.max())]})
assert np.array_equal(result[M],H[M]) and np.array_equal(result[~M&~filled],H[~M&~filled])
# Independent synthetic-hole holdouts on actual qualified original samples:
# deterministic fixed seed choosing 24 disjoint circular masks at each radius,
# every entire mask + 1-cell boundary verified. No tuning to their outcomes.
rng=np.random.default_rng(45045);held=[];centres=[]
for rad in [1,2,3]:
 test=[];tries=0
 while len(test)<24 and tries<20000:
  tries+=1;y,x=rng.integers(5,H.shape[0]-5,2)
  if any((y-yy)**2+(x-xx)**2<12**2 for yy,xx in centres):continue
  y0,x0=y-rad-1,x-rad-1;size=2*rad+3;sl=np.s_[y0:y0+size,x0:x0+size]
  if not M[sl].all():continue
  Y,X=np.indices((size,size));m=(Y-rad-1)**2+(X-rad-1)**2<=rad**2
  data=H[sl].copy();pred=harmonic(data,m);err=pred-data[m];test.extend([err.tolist()]);centres.append((int(y),int(x)))
 assert len(test)==24
 er=np.abs(np.concatenate(test));held.append({'radius_grid_cells':rad,'max_nearest_measured_distance_m':float(distance_transform_edt(m).max()*8),'independent_disjoint_synthetic_holes':len(test),'held_native_samples':len(er),'MAE_m':float(er.mean()),'median_abs_m':float(np.median(er)),'p95_abs_m':float(np.percentile(er,95))})
def save(name,a,dtype):
 f=d/name;out=gdal.GetDriverByName('GTiff').Create(str(f),H.shape[1],H.shape[0],1,dtype,options=['COMPRESS=DEFLATE','PREDICTOR=2','TILED=YES']);out.SetGeoTransform(D.GetGeoTransform());out.SetProjection(D.GetProjection());out.GetRasterBand(1).WriteArray(a);out=None;assert np.array_equal(gdal.Open(str(f)).ReadAsArray(),a);return hashlib.sha256(f.read_bytes()).hexdigest()
R={'scope':'Separated inferred harmonic continuation only enclosed small gaps <=24m to measured source. Original qualified cells and all other unqualified cells byte-identical. Synthetic held-out cells same-source interpolation test, NOT independent accuracy. No current access/terrain/climbing claim.','source_native_qualified_cells':int(M.sum()),'filled_inferred_cells':int(filled.sum()),'unfilled_unqualified_cells':int((~M&~filled).sum()),'filled_components':len(components),'max_filled_distance_m':float(gapdist[filled].max()),'largest_filled_component_cells':int(max(a['cells'] for a in components)),'independent_synthetic_hole_holdouts':held,'components':components,'derived_hashes':{'height':save('cp045-harmonic-height.tif',result,gdal.GDT_Float32),'inferred_mask':save('cp045-harmonic-inferred-mask.tif',filled.astype(np.uint8),gdal.GDT_Byte)}}
(d/'cp045-harmonic-audit.json').write_text(json.dumps(R,indent=2)+'\n');print(json.dumps({k:v for k,v in R.items() if k!='components'},indent=2))
