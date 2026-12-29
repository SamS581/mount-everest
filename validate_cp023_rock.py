#!/usr/bin/env python3
"""Conservative source eligibility audit only. No terrain generated if two
date bare/common/independent geometry coverage is insufficient."""
from pathlib import Path
import json,hashlib,gzip,base64
import numpy as np
from osgeo import gdal,ogr
from pyproj import Transformer
from scipy.ndimage import label,distance_transform_edt,map_coordinates
from PIL import Image,ImageDraw
gdal.UseExceptions();p=Path(__file__).parent;d=p/'data';ctx=json.loads((d/'cp023-rock-context-acquisition.json').read_text());earlier=json.loads((d/'cp023-season-acquisition.json').read_text());gem=json.loads((d/'cp023-gem-acquisition.json').read_text());cache=d/'satellite-cache'
hist=p/'cp016-historical-dem-v2.tif';assert hashlib.md5(hist.read_bytes()).hexdigest()=='a374ce38bc967b2b22d7533ce3515937'
ht=gdal.Open(str(hist));H=ht.ReadAsArray();hv=np.isfinite(H)&(H>5000)&(H<9000);hg=ht.GetGeoTransform()
src=gdal.Open(str(cache/'cp023-2024-10-28-scl.tif'));w,h=src.RasterXSize,src.RasterYSize;gt=src.GetGeoTransform()
ras=gdal.GetDriverByName('MEM').Create('',w,h,1,gdal.GDT_Byte);ras.SetProjection(src.GetProjection());ras.SetGeoTransform(gt)
rgi=ogr.Open(str(d/'cp023-rgi7-historic.geojson'));assert hashlib.sha256((d/'cp023-rgi7-historic.geojson').read_bytes()).hexdigest()==ctx['rgi']['sha256'];gdal.RasterizeLayer(ras,[1],rgi.GetLayer(),burn_values=[1]);gl=ras.ReadAsArray()>0
spacing=33.74669813433422/2;dist=distance_transform_edt(~gl)*spacing;outside=dist>45.
toUTM=Transformer.from_crs(3857,32645,always_xy=True);toMerc=Transformer.from_crs(32645,3857,always_xy=True)
X,Y=np.meshgrid(gt[0]+(np.arange(w)+.5)*gt[1],gt[3]+(np.arange(h)+.5)*gt[5]);E,N=toUTM.transform(X,Y)
hist_support=map_coordinates(hv.astype(float),[(N-hg[3])/hg[5]-.5,(E-hg[0])/hg[1]-.5],order=1,mode='constant',cval=0.)>.999
A=[]
for f in gem['items']:
 q=p/f['local_path'];assert hashlib.sha256(q.read_bytes()).hexdigest()==f['sha256'];ds=gdal.Open(str(q));A.append((ds.ReadAsArray(),ds.GetGeoTransform()))
assert A[0][1]==A[1][1];a,gg=A[0];b,_=A[1];assert a.shape==b.shape
va=np.isfinite(a[0]);vb=np.isfinite(b[0]);both=va&vb;conf=both&(np.abs(a[0]-b[0])>10);Z=np.where(va,a[0],b[0]);std=np.where(va,a[4],b[4]);spread=np.where(va,a[3]-a[1],b[3]-b[1]);valid=(va|vb)&~conf&(Z>5000)&(Z<9000)&np.isfinite(std)&np.isfinite(spread)&(std>=0)&(spread>=0)&(spread<120)
gh,gw=Z.shape;GX,GY=np.meshgrid(gg[0]+(np.arange(gw)+.5)*15,gg[3]-(np.arange(gh)+.5)*15);MX,MY=toMerc.transform(GX,GY);U=(MX-gt[0])/gt[1]-.5;V=(MY-gt[3])/gt[5]-.5
hvalid=map_coordinates(hv.astype(float),[(GY-hg[3])/hg[5]-.5,(GX-hg[0])/hg[1]-.5],order=1,mode='constant',cval=0.)>.999
def get(date,kind):
 f=cache/f'cp023-{date}-{kind}.tif';meta=(ctx if date in ctx['dates'] else earlier)['dates'][date][kind]
 assert hashlib.sha256(f.read_bytes()).hexdigest()==meta['sha256'];ds=gdal.Open(str(f));assert ds.GetGeoTransform()==gt;return ds.ReadAsArray()
def analyze(dates,held):
 s=[get(date,'scl') for date in dates+[held]];m=[x==5 for x in s];train=m[0]&m[1];rock=train&outside;historic=rock&hist_support;l,n=label(historic);area=np.bincount(l.ravel());area[0]=0.;maximum=int(area.max());interior=distance_transform_edt(historic)*spacing>30
 mG=map_coordinates(historic.astype(float),[V,U],order=0,mode='constant',cval=0.)>.5
 native=valid&hvalid&mG
 iou=lambda a,b:float((a&b).sum()/(a|b).sum()) if (a|b).any() else None
 report={'training_dates':dates,'held_whole_date':held,'class_counts':[{str(int(k)):int(v) for k,v in zip(*np.unique(x,return_counts=True))} for x in s],'common_bare_cells':int(train.sum()),'bare_train_iou':iou(m[0],m[1]),'common_bare_outside_RGI_buffer_cells':int(rock.sum()),'common_bare_outside_RGI_with_valid_1984_cells':int(historic.sum()),'max_connected_valid_historic_cells':maximum,'interior_over_30m_cells':int(interior.sum()),'independent_GEM_eligible_native_points':int(native.sum()),'reserved_whole_date_common_bare_agreement_count':int((historic&m[2]).sum()),'reserved_whole_date_agreement_fraction':float((historic&m[2]).sum()/historic.sum()) if historic.any() else None,'selection_gate':bool(maximum>=50 and interior.any() and native.sum()>=200)}
 # Source evidence composite, no authored terrain or visual interpretation.
 t=np.zeros((h,w,3),np.uint8);t[gl]=(37,85,145);t[train]=(255,150,65);t[historic]=(90,230,105);t[interior]=(255,255,0)
 rgb=[np.moveaxis(get(date,'visual'),0,-1) for date in dates+[held]]
 return report,rgb,t
reports=[];rows=[]
for dates,held in [(['2024-10-28','2024-11-07'],'2024-11-17'),(['2024-09-18','2024-10-13'],'2024-10-08')]:
 r,im,t=analyze(dates,held);reports.append(r);rows.append((im,t))
assert not any(r['selection_gate'] for r in reports),'A source candidate qualifies, needs independent blocked geometry fitting before any mesh'
out={'grid_shape':[w,h],'grid_local_interval_m':spacing,'RGI_historic_mask_cells':int(gl.sum()),'valid_historic_source_cells':int(hist_support.sum()),'GEM_native_measurements_finite':[int(va.sum()),int(vb.sum())],'GEM_valid_plausible_after_overlap_and_source_filter':int(valid.sum()),'GEM_1984_geographic_overlap_valid_points':int((valid&hvalid).sum()),'source_screen':reports,'disposition':'Rejected before alignment/mesh/render; independent evidence does not support modern stable rock replacement. No fine historic surface transferred into modern viewer. CP016 dated source remains optional.','scope':'Optical class/old glacier exclusion not a geological bedrock survey or modern weather/access claims. No real terrain navigation.'}
(d/'cp023-rock-stability-report.json').write_text(json.dumps(out,indent=2)+'\n')
# Raw source classifications and source support overlays for each date pair.
G=Image.new('RGB',(w*4,h*2+100),(16,20,24));draw=ImageDraw.Draw(G)
for j,((im,t),r) in enumerate(zip(rows,reports)):
 y=32+j*(h+35)
 for i,img in enumerate(im+[t]):G.paste(Image.fromarray(img),(i*w,y))
 for i,lab in enumerate(r['training_dates']+[r['held_whole_date'],'Support (not terrain)']):draw.text((i*w+4,y-20),lab,fill='white')
draw.text((10,h*2+80),'Blue: RGI historic ice • orange: two-date bare • green: valid historic outside 45m • yellow: interior >30m',fill='white')
G.save(p/'proof/CP023-rock-stability-source-screen.jpg',quality=94)
print(json.dumps(out,indent=2))
