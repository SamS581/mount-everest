#!/usr/bin/env python3
"""Native render self-sampling QA, not photographic or geometric truth."""
from pathlib import Path
import json,hashlib
from PIL import Image,ImageDraw
import numpy as np
p=Path(__file__).parent;d=p/'data'
def img(f):return np.asarray(Image.open(p/f),dtype=np.float32)
def sha(f):return hashlib.sha256((p/f).read_bytes()).hexdigest()
def srgb_down(a):
 x=a/255.;lin=np.where(x<=.04045,x/12.92,((x+.055)/1.055)**2.4)
 b=lin.reshape(450,2,800,2,3).mean((1,3));return np.clip(np.where(b<=.0031308,12.92*b,1.055*b**(1/2.4)-.055),0,1)*255
def save(a,name):Image.fromarray(np.round(np.clip(a,0,255)).astype(np.uint8)).save(p/name)
def maski(i):
 mask=img(f'egl-cp042-distance-mask-view-{i}.png')[:,:,0]>0;m=mask.copy()
 for dx,dy in [(2,0),(-2,0),(0,2),(0,-2),(1,1),(-1,-1),(1,-1),(-1,1)]:m&=np.roll(np.roll(mask,dy,axis=0),dx,axis=1)
 m[:2]=m[-2:]=False;m[:,:2]=m[:,-2:]=False
 return m
def stat(a,b,m):
 x=abs(a-b)[m]
 return {'mean_abs_channel':float(x.mean()),'p95_abs_channel':float(np.percentile(x,95)),'rmse':float(np.sqrt(np.mean(x*x)))}
rows=[];residuals=[];masks=[];data=[]
for i,j in enumerate([2,10,6,11],1):
 names={'base':f'egl-cp041-curved-view-{j}.png','hi':f'egl-cp042-hires-view-{i}.png','albedo':f'egl-cp042-albedo-diag-view-{i}.png','normal':f'egl-cp042-normal-diag-view-{i}.png','filtered':f'egl-cp042-filtered-view-{i}.png','filtered_high':f'egl-cp042-filtered-hires-view-{i}.png'}
 low=img(names['base']);ref=srgb_down(img(names['hi']));candidate=img(names['filtered']);cref=srgb_down(img(names['filtered_high']))
 save(ref,f'cp042-downsample-ref-{i}.png');save(cref,f'cp042-filtered-downsample-ref-{i}.png')
 m=maski(i);masks.append(m)
 A=img(names['albedo']);B=img(names['normal'])
 row={'view':i,'prior_view':j,'distant_interior_pixels':int(m.sum()),'baseline_vs_original_ref':stat(low,ref,m),'albedo_only_vs_original_ref':stat(A,ref,m),'normal_only_vs_original_ref':stat(B,ref,m),'filtered_vs_original_ref':stat(candidate,ref,m),'filtered_vs_own_ref':stat(candidate,cref,m),'ref_signal_change':stat(cref,ref,m),'raw_sha256':{k:sha(v) for k,v in names.items()}}
 rows.append(row);residuals.append((low-ref,candidate-ref,candidate-cref));data.append((low,ref,A,B,candidate,cref))
for row in rows:
 print('view',row['view'],'base',row['baseline_vs_original_ref']['mean_abs_channel'],'albedo',row['albedo_only_vs_original_ref']['mean_abs_channel'],'norm',row['normal_only_vs_original_ref']['mean_abs_channel'],'both',row['filtered_vs_original_ref']['mean_abs_channel'],'ownref',row['filtered_vs_own_ref']['mean_abs_channel'],'signal',row['ref_signal_change']['mean_abs_channel'])
pairs=[]
for i,j in [(0,1),(2,3)]:
 m=masks[i]&masks[j];old=stat(residuals[i][0],residuals[j][0],m);both=stat(residuals[i][1],residuals[j][1],m);own=stat(residuals[i][2],residuals[j][2],m)
 pairs.append({'views':[i+1,j+1],'paired_interior_pixels':int(m.sum()),'baseline_sampling_residual_change':old,'filtered_residual_change_original_ref':both,'filtered_residual_change_own_ref':own})
 print('PAIR',i+1,j+1,old['mean_abs_channel'],both['mean_abs_channel'],own['mean_abs_channel'])
report={'scope':'Actual native render sampling QA on actual distant 800-16000m terrain mask eroded 2px. 2x supersampled original and filtered actual tone-mapped framebuffers downsampled in sRGB-linear light. Not photo ground truth, absolute geometry or external accuracy. Translation-pair residuals relative to same-pose supersample remove expected camera change approximately, no direct raw pixel motion claim.','rows':rows,'translation_pairs':pairs}
(d/'cp042-sampling-validation.json').write_text(json.dumps(report,indent=2)+'\n')
can=Image.new('RGB',(1200,4*250),(18,18,18));di=ImageDraw.Draw(can)
for i,items in enumerate(data):
 for j,(a,title) in enumerate(zip([items[0],items[1],items[4]],['Prior 800×450','Original 2x reference','Filtered 800×450'])):
  im=Image.fromarray(np.round(np.clip(a,0,255)).astype(np.uint8)).resize((400,225));x=j*400;y=i*250;can.paste(im,(x,y+22));di.text((x+5,y+4),f'{title} | frozen view {i+1}',fill='white')
can.save(p/'proof/CP042-matched-sampling-qa.jpg',quality=94)
# A crop is raw underlying render pixels, not a filtered visual illustration.
can=Image.new('RGB',(2*500,3*245),(15,15,15));di=ImageDraw.Draw(can)
for j,(a,label) in enumerate(zip(data[2],['Prior','Original 2x ref','Albedo only','Normal only','Candidate','Candidate 2x ref'])):
 im=Image.fromarray(np.round(np.clip(a,0,255)).astype(np.uint8)).crop((0,180,500,400));x=500*(j%2);y=245*(j//2);can.paste(im,(x,y+22));di.text((x+5,y+5),label,fill='white')
can.save(p/'proof/CP042-causal-material-crop.jpg',quality=94)
