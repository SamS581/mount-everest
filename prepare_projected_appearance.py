#!/usr/bin/env python3
"""Experimental CC BY source appearance projected on geographic DEM.
No photo plane/sky backdrop, no survey or exact source-camera claim.
The source pose is a virtual fit and photo colors include recorded lighting.
"""
import json,base64,hashlib,math
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
from scipy.ndimage import label,distance_transform_edt,maximum_filter,minimum_filter,gaussian_filter
root=Path(__file__).parent;d=root/'data'
photo_path=root/'proof'/'reference-argen-everest-nuptse.jpg'
assert hashlib.sha256(photo_path.read_bytes()).hexdigest()=='03785e033b97fa0272bc0459d395205df552373bc774be5c706472a480b19e24'
depth_path=root/'egl-cp007-source-depth-view-1.png'
depth_raw=np.asarray(Image.open(depth_path).convert('RGB'));H,W,_=depth_raw.shape
assert (W,H)==(800,565)
photo=np.asarray(Image.open(photo_path).convert('RGB').resize((W,H),Image.Resampling.LANCZOS))
q=depth_raw.astype(float);depth=q[:,:,0]*256+q[:,:,1];facing=q[:,:,2]/255
geom=depth>0
# Source photograph sky classification: only blue connected to top edge is
# considered sky. Then use the deepest sky for each column, conservatively
# discarding horizon-adjacent source pixels and clouds/sky elsewhere.
r,g,b=photo.astype(float).transpose(2,0,1)
blue=(b-r>24)&(b-g>6)&(b>r*1.27)&(b>g*1.07)
labels,_=label(blue);ids=set(np.unique(labels[0,:]).tolist())-{0};connected=np.isin(labels,list(ids))
ys=np.max(np.where(connected,np.arange(H)[:,None],-1),axis=0)
sky=np.arange(H)[:,None]<=ys[None,:]
# Never project clouds or sky pixels near either source or geometry outline.
# 18–34px margin absorbs approximate source silhouette mismatch; unknown
# and foreground remain the physical model.
# Bounded source-image alignment, not geometry deformation.
# Match identifiable ridge features in the fitted photo to the actual
# source-depth skyline. Controls are manually identified at reference
# pose, and only the (previously selected) photo ridge marks participate;
# previously reserved ridge marks remain reserved. Apply a small smooth
# correction mostly near the upper slopes; preserve original lower image.
geoTop=np.argmax(geom,axis=0)
from scipy.ndimage import map_coordinates
actualX=np.array([0,96,247,360,439,621,700,794,799],float)
photoX=np.array([0,110,275,351,450,646,700,794,799],float)
outY,outX=np.meshgrid(np.arange(H),np.arange(W),indexing='ij')
xShift=np.interp(np.arange(W),actualX,photoX)-np.arange(W)
fade=np.clip(1-(outY-geoTop[None,:])/(H*.55),0,1)
xMap=np.clip(outX+xShift[None,:]*fade,0,W-1)
marks=json.loads((d/'scenic-vista-report.json').read_text())
fit=np.array(marks['selection_ridge_marks_in_800x565']+marks['reference_peak_marks_in_800x565']);fit=fit[np.argsort(fit[:,0])]
# Refine y on trusted visible silhouette only; small correction bounded
# to ±25px and decays over the upper slope. Does not fabricate missing image.
rawDy=np.interp(np.arange(W)+xShift,fit[:,0],fit[:,1])-geoTop
dy=np.clip(gaussian_filter(rawDy,3),-25,25)
yFade=np.clip(1-(outY-geoTop[None,:])/(H*.40),0,1)
yMap=np.clip(outY+dy[None,:]*yFade,0,H-1)
# Store only the explicitly registered appearance as texture. Source
# photo remains unchanged and credited in repository, not a sky plate.
photo=np.stack([map_coordinates(photo[:,:,i],[yMap,xMap],order=1,mode='nearest') for i in range(3)],axis=-1).astype(np.uint8)
source_ok=map_coordinates((~sky).astype(np.uint8),[yMap,xMap],order=0,mode='nearest').astype(bool)
sky=~source_ok
source_dist=distance_transform_edt(source_ok)
geo_dist=distance_transform_edt(geom)
safe=np.minimum(source_dist,geo_dist)
def sm(a,b,v):t=np.clip((v-a)/(b-a),0,1);return t*t*(3-2*t)
# Source-visible front surfaces only. Erode significant geometric depth
# discontinuities to avoid stretched appearance bleeding across ridges.
local_min=minimum_filter(np.where(geom,depth,99999),size=3)
local_max=maximum_filter(depth,size=3)
depth_range=local_max-local_min
diff_edge=geom&(depth_range>np.maximum(90,depth*.032))
edge_distance=distance_transform_edt(~diff_edge)
mask=sm(3,12,safe)*(.65+.35*sm(0,4,edge_distance))*sm(.035,.20,facing)*sm(450,1100,depth)
# Source photo's close foreground is least well registered; keep it physical.
rows=np.arange(H)[:,None]/H
mask*=1-sm(.91,.99,rows)
mask*=geom
# Keep source confidence at zero if blue sky reaches this actual mask pixel.
mask*=source_ok
packed=np.empty_like(depth_raw);packed[:,:,0]=depth_raw[:,:,0];packed[:,:,1]=depth_raw[:,:,1];packed[:,:,2]=np.round(mask*255).astype(np.uint8)
def pack(a):
 raw=np.ascontiguousarray(a.astype(np.uint8)).tobytes()
 return dict(width=a.shape[1],height=a.shape[0],sha256=hashlib.sha256(raw).hexdigest(),b64=base64.b64encode(raw).decode())
camera=json.loads((root/'egl-camera.json').read_text())['vista'][0]
E=np.array([camera['x'],camera['eye'],camera['z']])
yaw,pitch,roll=camera['yaw'],camera['pitch'],camera['roll']
F=np.array([math.sin(yaw)*math.cos(pitch),math.sin(pitch),-math.cos(yaw)*math.cos(pitch)])
R=np.cross(F,[0,1,0]);R/=np.linalg.norm(R);U=np.cross(R,F)
R,U=R*math.cos(roll)+U*math.sin(roll),U*math.cos(roll)-R*math.sin(roll)
out={'photo':pack(photo),'depthMask':pack(packed),'camera':{'E':E.tolist(),'F':F.tolist(),'R':R.tolist(),'U':U.tolist(),'aspect':W/H,'tanV':math.tan(math.radians(camera['vfov']/2))},'source_sha256':hashlib.sha256(photo_path.read_bytes()).hexdigest(),'depth_pass_sha256':hashlib.sha256(depth_path.read_bytes()).hexdigest(),'source_registration':{'actual_x_controls':actualX.tolist(),'reference_x_controls':photoX.tolist(),'max_horizontal_source_px':float(np.max(np.abs(xMap-outX))),'max_vertical_source_px':float(np.max(np.abs(yMap-outY))),'limits':'bounded fixed source UV appearance correction near ridge, not DEM deformation or exact camera calibration'},'mask_policy':'source sky and geometry silhouette erosion; same-mesh linear depth, proximity gate, frontier depth discontinuity fade, incidence and foreground fade'}
(d/'projected-appearance.json').write_text(json.dumps(out,separators=(',',':'))+'\n')
rep={'reference':'© Vyacheslav Argenberg, CC BY 4.0, Wikimedia Commons; VISTA_REFERENCE.md','reference_resize':[W,H],'camera':out['camera'],'source_mask_pixel_count':int(source_ok.sum()),'geometry_pixel_count':int(geom.sum()),'nonzero_projected_confidence_count':int(np.count_nonzero(packed[:,:,2])),'strong_projected_confidence_count':int(np.count_nonzero(packed[:,:,2]>=160)),'mean_confidence_on_geometry':float(mask[geom].mean()),'depth_range_m':list(map(float,[depth[geom].min(),depth[geom].max()])),'eligible_depth_range_m':list(map(float,[depth[mask>.01].min(),depth[mask>.01].max()])),'source_sky_projected_count':int(np.count_nonzero((packed[:,:,2]>0)&sky)),'geometry_sky_projected_count':int(np.count_nonzero((packed[:,:,2]>0)&~geom)),'source_registration':out['source_registration'],'source_depth_sha256':out['depth_pass_sha256'],'maximum_source_color_blend':.90,'distance_fade_m':[12,45],'limits':'Approximate source-camera silhouette fit, source image lighting baked, no recovered physical albedo, no precise location-specific surface reconstruction below DEM resolution. Geographic fixed world projection on actual mesh only, never a camera-facing photo backdrop.'}
(d/'projected-appearance-report.json').write_text(json.dumps(rep,indent=2)+'\n')
# Clearly distinguish data visualization from photo and rendered experience.
depth_color=np.zeros_like(photo);dd=np.clip(depth/15000,0,1);depth_color[:,:,0]=np.uint8(dd*255);depth_color[:,:,1]=np.uint8(np.sqrt(dd)*200);depth_color[:,:,2]=np.uint8((1-dd)*180*geom);depth_color[~geom]=0
canvas=Image.new('RGB',(W*2,H+46),(17,21,28));canvas.paste(Image.fromarray(depth_color),(0,0));canvas.paste(Image.fromarray(np.repeat(packed[:,:,2,None],3,axis=2)),(W,0));draw=ImageDraw.Draw(canvas);draw.text((8,H+6),'Actual source-pose mesh depth (colored for inspection)',fill='white');draw.text((W+8,H+6),'Projection confidence: eroded geometric and photographic support',fill='white');draw.text((8,H+22),'No projection on sky or unsupported foreground; no photographic backdrop',fill='white');canvas.thumbnail((1000,650));canvas.save(root/'proof'/'CP007-projection-support.jpg',quality=93)
print(json.dumps(rep,indent=2))
