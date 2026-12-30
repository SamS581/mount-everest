#!/usr/bin/env /usr/bin/python3
from pathlib import Path
from osgeo import gdal
import numpy as np,json,hashlib
from PIL import Image,ImageDraw
p=Path(__file__).parent;d=p/'data';meta=json.load(open(d/'cp035-optical-acquisition.json'));gdal.UseExceptions()
dates=meta['training_dates']+[meta['whole_date_holdout']];a=[];gt=None
for date in dates:
 f=d/f'cp035-2017-{date[5:]}-scl.tif';q=meta['dates'][date]['bands']['scl'];assert hashlib.sha256(f.read_bytes()).hexdigest()==q['sha256']
 z=gdal.Open(str(f));gt=z.GetGeoTransform() if gt is None else gt;assert z.GetGeoTransform()==gt;a.append(z.ReadAsArray())
m=[np.isin(x,[4,5,6,11]) for x in a]
train=m[0]&m[1];held=train&m[2];bare=(a[0]==5)&(a[1]==5)&(a[2]==5);snow=(a[0]==11)&(a[1]==11)&(a[2]==11)
report={'native_classification_posting_m':20,'native_shape':list(a[0].shape),'native_geotransform':gt,'training_dates':dates[:2],'whole_held_date':dates[2],'source_clear_counts':[int(x.sum()) for x in m],'source_clear_fractions':[float(x.mean()) for x in m],'training_both_clear_count':int(train.sum()),'training_both_clear_fraction':float(train.mean()),'three_date_clear_count':int(held.sum()),'three_date_clear_fraction':float(held.mean()),'three_date_clear_bare_agreement_count':int(bare.sum()),'three_date_snow_agreement_count':int(snow.sum()),'disposition':'reject scene-scale color transfer before RGB acquisition; same-source dates insufficient clear bare support. No actual renderer, no simulated source image.'}
(d/'cp035-optical-mask-report.json').write_text(json.dumps(report,indent=2)+'\n')
# actual pixel classifications only (false color), no imagery acquisition.
pal=np.zeros((256,3),np.uint8);pal[2]=(75,70,68);pal[3]=(61,61,80);pal[4]=(63,160,75);pal[5]=(163,115,58);pal[6]=(45,123,197);pal[7]=(100,100,100);pal[8]=(132,125,154);pal[9]=(188,170,205);pal[10]=(165,146,190);pal[11]=(230,242,247)
w,h=a[0].shape[1]*2,a[0].shape[0]*2;canvas=Image.new('RGB',(w*3,h+64),(17,20,24));dr=ImageDraw.Draw(canvas)
for i,(date,Z) in enumerate(zip(dates,a)):
 im=Image.fromarray(pal[Z]).resize((w,h),Image.Resampling.NEAREST);canvas.paste(im,(w*i,32));dr.text((w*i+10,7),date+f' clear {m[i].mean()*100:.1f}%',fill='white')
dr.text((12,h+42),'False-color source SCL classes, purple=cloud, white=snow, brown=bare. No actual image texture.',fill='white')
canvas.save(p/'proof/CP035-dated-optical-mask-screen.jpg',quality=93);print(json.dumps(report,indent=2))
