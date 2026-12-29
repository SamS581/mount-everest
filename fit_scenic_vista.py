#!/usr/bin/env python3
"""Reference-guided fictional visual camera fit, not a real-world route.
Two peak anchors calibrate camera projection; separate ridge samples evaluate
the composition. The photograph has no verified exact position.
"""
import json,base64,hashlib,math
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
from scipy.optimize import least_squares
from scipy.ndimage import map_coordinates
root=Path(__file__).parent;d=root/'data'
meta=json.loads((d/'lod-report.json').read_text());s=meta['step_m'];origin=meta['origin_px']
A=np.zeros((1024,1024),dtype=np.float32)
for j in range(4):
 for i in range(4):
  im=np.asarray(Image.open(d/'source-cache'/f'12-{3035+i}-{1714+j}.png')).astype(float)
  A[j*256:(j+1)*256,i*256:(i+1)*256]=im[:,:,0]*256+im[:,:,1]+im[:,:,2]/256-32768
# Use selected Copernicus candidate in its bounded region.
md=json.loads((d/'mountain-dem.json').read_text());b=np.frombuffer(base64.b64decode(md['b64']),np.uint8).reshape(md['height'],md['width'],5)
H=np.ascontiguousarray(b[:,:,:2]).view('<u2').reshape(md['height'],md['width'])*md['height_scale']+md['height_offset']
A[md['R0']:md['R1']+1,md['C0']:md['C1']+1]=H[::md['sub'],::md['sub']]
def peak(r,c,n=18):
 q=A[r-n:r+n+1,c-n:c+n+1];j,i=np.unravel_index(np.argmax(q),q.shape);R=r-n+j;C=c-n+i;return int(C),int(R),float(A[R,C])
peaks=[peak(529,516,16),peak(600,403,16)]
# Marked source summit pixels on an 800×565 scaled copy of the CC BY 4.0
# photograph. Other skyline samples below are not used in the projection fit.
anchors=np.array([[351.5,117.5],[646.0,65.5]])
# Distinct ridge contours visible in the photo (avoid obvious cloud wisps);
# calibration uses only the summit anchors; this ridge set selects position.
select=np.array([[0,184],[30,195],[120,239],[160,211],[190,193],[225,173],[252,161],[275,157],[330,129],[373,127],[400,155],[520,154],[550,124],[575,108],[601,88],[674,99],[699,145],[728,150],[753,175],[799,177]])
# Fixed held-out intermediate ridge coordinates reserved until after selection.
hold=np.array([[15,189],[142,225],[208,182],[264,159],[340,122],[386,140],[536,140],[589,98],[660,81],[712,148],[780,176]])
W=800;HH=565;aspect=W/HH
def point(c,r,h):return np.array([c*s,h,r*s])
P=np.array([point(*p) for p in peaks])
def basis(yaw,pitch):
 return np.array([math.sin(yaw)*math.cos(pitch),math.sin(pitch),-math.cos(yaw)*math.cos(pitch)]),np.array([math.cos(yaw),0,math.sin(yaw)])
def project(v,par):
 yaw,pitch,vf=par[:3];F,R=basis(yaw,pitch);U=np.cross(R,F);z=v@F
 f=HH*.5/math.tan(vf*.5)
 x=f*(v@R)/z;y=-f*(v@U)/z
 if len(par)>3:
  cr,sr=np.cos(par[3]),np.sin(par[3]);x,y=cr*x-sr*y,sr*x+cr*y
 return np.stack([W*.5+x,HH*.5+y],axis=-1)
def orient(c,r,h):
 v=P-point(c,r,h)
 yaw=np.arctan2(v[:,0],-v[:,2]).mean();pitch=np.arctan2(v[:,1],np.hypot(v[:,0],v[:,2])).mean()-math.radians(10)
 q=least_squares(lambda par:(project(v,par)-anchors).ravel(),[yaw,pitch,math.radians(49)],bounds=([.4,-.3,.60],[2.5,.8,1.15]),max_nfev=30)
 return q.x,float(np.sqrt(np.mean(q.fun**2)))
def trace(c,r,h,par,near=False):
 yaw,pitch,vf=par[:3];fov=2*np.arctan(aspect*np.tan(vf/2))
 az=yaw+np.linspace(-fov/2-.2,fov/2+.2,700)
 dist=np.arange(.15,8,.15) if near else np.arange(1.5,460,1.5)
 x=c+np.sin(az[:,None])*dist[None,:];z=r-np.cos(az[:,None])*dist[None,:]
 valid=(x>=0)&(x<=1023)&(z>=0)&(z<=1023)
 height=map_coordinates(A,[z,x],order=1,mode='nearest');el=np.arctan2(height-h,dist[None,:]*s);el=np.where(valid,el,-10).max(axis=1)
 rays=np.stack([np.sin(az)*np.cos(el),np.sin(el),-np.cos(az)*np.cos(el)],axis=-1)
 xy=project(rays,par);order=np.argsort(xy[:,0]);return xy[order]
def near_occlusion(c,r,h,par):
 # A fictional scenic composition should show the valley, not merely the
 # peaks over a close uphill obstruction. Evaluate the projected horizon of
 # the nearby source surface only; the source photo shows foreground low
 # in the frame. This is visual camera placement, not location accessibility.
 xy=trace(c,r,h,par,near=True)
 xx=np.linspace(20,780,32);yy=np.interp(xx,xy[:,0],xy[:,1])
 return float(np.mean(np.clip(440-yy,0,None))),float(np.min(yy))
def err(xy,points):return float(np.sqrt(np.mean((np.interp(points[:,0],xy[:,0],xy[:,1])-points[:,1])**2)))
cand=[]
# Broad west-side visual hypothesis, not route or measured camera. Ground
# altitude only from public DSM; actual virtual eye height fixed 1.65 m.
for r in range(460,565,4):
 for c in range(200,341,4):
  h=float(A[r,c])+1.65
  if not 5100<=h<=6150:continue
  try:par,anchor=orient(c,r,h)
  except Exception:continue
  if anchor<18:cand.append((anchor,c,r,h,par))
cand.sort(key=lambda q:q[0]);evaluated=[]
# Evaluate skyline on best landmark fits; physically visible horizon.
for anchor,c,r,h,par in cand[:120]:
 xy=trace(c,r,h,par);score=err(xy,select)
 occlusion,_=near_occlusion(c,r,h,par);evaluated.append((score+anchor*.4+occlusion*.65,anchor,c,r,h,par,xy))
evaluated.sort(key=lambda q:q[0])
# Local refinement centered on 5 top candidate scenery positions.
for _,_,c0,r0,_,_,_ in evaluated[:5]:
 for r in range(r0-4,r0+5):
  for c in range(c0-4,c0+5):
   h=float(A[r,c])+1.65
   if not 5100<=h<=6150:continue
   try:par,anchor=orient(c,r,h)
   except Exception:continue
   if anchor>18:continue
   xy=trace(c,r,h,par);score=err(xy,select)
   occlusion,_=near_occlusion(c,r,h,par);evaluated.append((score+anchor*.4+occlusion*.65,anchor,c,r,h,par,xy))
evaluated.sort(key=lambda q:q[0])
# Joint projection refinement on the selected contour (never reserved marks).
# Fixed horizon geometry over a broad angular interval, allowing a small
# reference-camera roll without changing simulated world position.
refined=[]
for _,_,c,r,h,par,_ in evaluated[:32]:
 az=np.linspace(.50,2.80,1000);dist=np.arange(1.5,460,1.5)
 x=c+np.sin(az[:,None])*dist[None,:];z=r-np.cos(az[:,None])*dist[None,:]
 valid=(x>=0)&(x<=1023)&(z>=0)&(z<=1023)
 height=map_coordinates(A,[z,x],order=1,mode='nearest');el=np.where(valid,np.arctan2(height-h,dist[None,:]*s),-10).max(axis=1)
 rays=np.stack([np.sin(az)*np.cos(el),np.sin(el),-np.cos(az)*np.cos(el)],axis=-1)
 v=P-point(c,r,h)
 def projected(par):
  q=project(rays,par);order=np.argsort(q[:,0]);return q[order]
 def residual(par):
  xy=projected(par);return np.concatenate([(project(v,par)-anchors).ravel()*2.5,np.interp(select[:,0],xy[:,0],xy[:,1])-select[:,1]])
 q=least_squares(residual,[*par,0],bounds=([.4,-.3,.60,-.065],[2.5,.8,1.15,.065]),max_nfev=60)
 xy=projected(q.x);anchor=float(np.sqrt(np.mean((project(v,q.x)-anchors)**2)))
 occlusion,_=near_occlusion(c,r,h,q.x);refined.append((float(np.sqrt(np.mean(q.fun**2)))+occlusion*.65,anchor,c,r,h,q.x,xy))
refined.sort(key=lambda q:q[0]);_,anchor,c,r,h,par,xy=refined[0]
chosen={'x_m':(c-origin)*s,'z_m':(r-origin)*s,'source_grid_col':c,'source_grid_row':r,'eye_above_surface_m':1.65,'source_elevation_m':h-1.65,'yaw_rad':float(par[0]),'pitch_rad':float(par[1]),'photo_vfov_deg':float(np.degrees(par[2])),'photo_roll_rad':float(par[3]),'source_aspect':aspect}
report={'reference':'© Vyacheslav Argenberg, CC BY 4.0 (Wikimedia Commons; VISTA_REFERENCE.md)','candidates_peak_qualified':len(cand),'candidates_contour_evaluated':len(evaluated),'source_peaks_pixels':peaks,'reference_peak_marks_in_800x565':anchors.tolist(),'selection_ridge_marks_in_800x565':select.tolist(),'reserved_ridge_marks_in_800x565':hold.tolist(),'peak_RMS_px':anchor,'selection_ridge_RMS_px':err(xy,select),'reserved_ridge_RMS_px':err(xy,hold),'near_occlusion_screen_penalty_px':near_occlusion(c,r,h,par)[0],'virtual_composition':chosen,'limits':'Source photo exact position unknown; pose is a visual fit, not a reconstructed photograph camera or real-world access location. Source geometry has limited resolution and dates differ. Reserved ridge points are within the same reference image, not an independent image. Not a real-life climbing route or location recommendation.'}
(d/'scenic-vista.json').write_text(json.dumps(chosen,indent=2)+'\n');(d/'scenic-vista-report.json').write_text(json.dumps(report,indent=2)+'\n')
# Real source photo overlay and derived source skyline: not an actual render.
im=Image.open(root/'proof'/'reference-argen-everest-nuptse.jpg').convert('RGB').resize((W,HH));draw=ImageDraw.Draw(im)
for a,b in zip(xy[:-1],xy[1:]):
 if -2<=a[0]<=W+2 and -2<=b[0]<=W+2:draw.line([tuple(a),tuple(b)],fill=(242,240,35),width=2)
for pts,col in ((anchors,'lime'),(select,'cyan'),(hold,'magenta')):
 for x,y in pts:draw.ellipse((x-3,y-3,x+3,y+3),fill=col)
canvas=Image.new('RGB',(W,HH+48),(15,20,27));canvas.paste(im,(0,0));draw=ImageDraw.Draw(canvas);draw.text((6,HH+5),'Reference overlay (not a render): yellow source silhouette, green fit peaks, cyan selection, pink reserved points',fill='white');draw.text((6,HH+24),'Photo (resized + overlay): © Vyacheslav Argenberg / CC BY 4.0 / Wikimedia Commons',fill='white')
canvas.save(root/'proof'/'CP006-silhouette-fitting-overlay.jpg',quality=93)
print(json.dumps(report,indent=2))
