#!/usr/bin/env /usr/bin/python3
"""Choose bounded 4m dated source crop from actual CP047 physical intersections;
visual study only. Predeclared deterministic coverage, not real route planning."""
import json,hashlib
from pathlib import Path
import numpy as np
from PIL import Image
from osgeo import gdal
from pyproj import Transformer
p=Path(__file__).parent;d=p/'data';gdal.UseExceptions()
lod=json.loads((d/'lod-report.json').read_text());bounds=json.loads((d/'satellite-acquisition.json').read_text())['grid']['bounds'];st=(bounds[2]-bounds[0])/1024;s=lod['step_m']
tr=Transformer.from_crs(3857,32645,always_xy=True)
def UTM(x,z):return tr.transform(bounds[0]+(x/s+511.5)*st,bounds[3]-(z/s+511.5)*st)
source=json.loads((d/'cp034-pleiades-header.json').read_text());T=lambda k:source['tags'][str(k)]['value'];W,H=T(256)[0],T(257)[0];X,Y,_=T(33922)[3:];area=[X,Y-4*H,X+4*W,Y]
# Prior independently qualified 8m source support for comparison, not ground truth.
patches=[]
for k in ['cp043-native','cp045-near','cp047-turned']:
 ds=gdal.Open(str(d/f'{k}-aux.tif'));aux=ds.ReadAsArray();gt=ds.GetGeoTransform();v=(aux[0]==1)&(aux[1]>0)&(aux[1]<=100)
 patches.append((gt,v))
def support(e,n):
 out=np.zeros(e.shape,bool)
 for gt,v in patches:
  x=np.floor((e-gt[0])/8).astype(np.int32);y=np.floor((gt[3]-n)/8).astype(np.int32)
  ok=(x>=0)&(x<v.shape[1])&(y>=0)&(y<v.shape[0]);out[ok]|=v[y[ok],x[ok]]
 return out
views=json.loads((d/'cp047-turn-views.json').read_text())['views'];data=[]
for i in [1,2,3,4]:
 # First three forward views exact retained from old CP045; actual turned
 # candidate coordinate frame corresponds to current CP047 view4.
 prefix='egl-cp047-candidate-world' if i==4 else 'egl-cp047-world';j=1 if i==4 else i
 coords=[]
 for ax in 'xyz':
  a=np.asarray(Image.open(p/f'{prefix}-{ax}-view-{j}.png')).astype(np.int32);coords.append(((a[:,:,0]<<16)|(a[:,:,1]<<8)|a[:,:,2])/16-200000)
 Q=np.stack(coords,-1);v=views[i-1];eye=np.array([v['x'],v['eye'],v['z']]);dist=np.linalg.norm(Q-eye,axis=-1);e,n=UTM(Q[:,:,0],Q[:,:,2])
 valid=(Q[:,:,1]>-1500)&(dist>15)&(dist<3000)&(e>area[0])&(e<area[2])&(n>area[1])&(n<area[3])&support(e,n)
 data.append((e[valid],n[valid],dist[valid]))
ex,ny=UTM(views[0]['x'],views[0]['z'])
# Fixed 2400m x 1800m box, 200m centre grid, include all existing eye support.
# Score min inter-sector coverage, then mean distance-weighted visibility.
rank=[]
for E in np.arange(np.floor(ex/200)*200-800,np.floor(ex/200)*200+1000,200):
 for N in np.arange(np.floor(ny/200)*200-600,np.floor(ny/200)*200+800,200):
  B=[float(E-1200),float(N-900),float(E+1200),float(N+900)]
  if not (B[0]+100<ex<B[2]-100 and B[1]+100<ny<B[3]-100):continue
  counts=[];weights=[]
  for e,n,r in data:
   m=(e>=B[0]+30)&(e<B[2]-30)&(n>B[1]+30)&(n<B[3]-30);counts.append(int(m.sum()));weights.append(float((np.exp(-r[m]/1200)).sum()/max(1,np.exp(-r/1200).sum())))
  score=.5*min(weights[0],weights[3])+.5*np.mean([weights[0],weights[3]])
  rank.append(dict(bounds=B,counts=counts,weighted_fraction=weights,score=float(score)))
rank.sort(key=lambda r:-r['score'])
# No new elevation data fetched or viewed in ranking.
selected=rank[0];result=dict(scope='Fictional visual study of new finer 2017 native terrain only, no real access, route, conditions or safety. Prior coordinate images and 2002-16 8m source support used to select bounded source crop before seeing elevations.',source_area=area,visible_eligible=[len(a[0]) for a in data],selected=selected,top_candidates=rank[:10],raw_row_budget_bytes=int((selected['bounds'][3]-selected['bounds'][1])/4+2)*W*4)
(d/'cp054-visible-crop-audit.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
