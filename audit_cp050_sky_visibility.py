#!/usr/bin/env /usr/bin/python3
"""Actual sky pixel source sampling verification. No local weather or photo accuracy."""
from pathlib import Path
import json,hashlib,base64,numpy as np
from PIL import Image,ImageDraw
from scipy.ndimage import map_coordinates
p=Path(__file__).parent;d=p/'data';Q=json.load(open(d/'cp040-peak-native-views.json'))['highest_views'];Q=Q+[dict(Q[8],yaw=Q[6]['yaw'])]
hdr=json.load(open(d/'cp022-sky-hdr.json'));raw=base64.b64decode(hdr['b64']);A=np.frombuffer(raw,np.uint8).reshape(hdr['height'],hdr['width'],3).astype(float);H,W=A.shape[:2];R0=6371000.;reports=[]
# Wrap azimuth exactly, clamp v. Texture upload rows used unchanged.
P=np.pad(A,((1,1),(1,1),(0,0)),mode='wrap');P[0]=P[1];P[-1]=P[-2]
for i,q in enumerate(Q,1):
 mask=np.asarray(Image.open(p/f'egl-cp050-mask-view-{i}.png'))[:,:,:3];assert np.isin(mask,[0,255]).all();M=mask[:,:,0]>127;h,w=M.shape
 yaw,pitch=q['yaw'],q['pitch'];F=np.array([np.sin(yaw)*np.cos(pitch),np.sin(pitch),-np.cos(yaw)*np.cos(pitch)]);R=np.cross(F,[0,1,0]);R/=np.linalg.norm(R);U=np.cross(R,F);Y,X=np.indices(M.shape)
 v=F+(2*(X+.5)/w-1)[:,:,None]*(w/h)*np.tan(np.deg2rad(25))*R+(1-2*(Y+.5)/h)[:,:,None]*np.tan(np.deg2rad(25))*U;v/=np.linalg.norm(v,axis=2,keepdims=True)
 az=np.arctan2(v[:,:,0],-v[:,:,2])/(2*np.pi)+.5;e=np.arcsin(np.clip(v[:,:,1],-1,1));dip=np.arccos(R0/(R0+q['eye']+5000))
 e0=np.maximum(e,0);e1=np.clip((e+dip)*(np.pi/2)/(np.pi/2+dip),0,np.pi/2)
 def lookup(angle):
  uv=np.clip((1-angle/(np.pi/2))*.5,.00098,.49902)
  x=np.mod(az,1)*W-.5+1;y=uv*H-.5+1
  return np.stack([map_coordinates(P[:,:,k],[y,x],order=1,mode='nearest') for k in range(3)],-1),uv
 ref0,u0=lookup(e0);ref1,u1=lookup(e1)
 old=np.asarray(Image.open(p/f'egl-cp049-candidate-view-{i}.png'),float);new=np.asarray(Image.open(p/f'egl-cp050-candidate-view-{i}.png'),float)
 band=M&(e<0)&(e>=-dip);unknown=M&(e<-dip)
 assert band.any()
 # Actual adjacent vertical differences in the formerly constant HDR-row
 # band; increased source variation is an engineering proxy, not realism.
 adj=band[1:]&band[:-1];D0=np.abs(old[1:]-old[:-1]);D1=np.abs(new[1:]-new[:-1])
 # Source mapping exact expected RGB, excludes geometry and no photo labels.
 a0=float(np.abs(old[M]-ref0[M]).mean());a1=float(np.abs(new[M]-ref1[M]).mean());assert a0<1.1 and a1<1.1,(i,a0,a1)
 report={'view':i,'actual_sky_pixels':int(M.sum()),'old_below_horizontal_sky_pixels':int((M&(e<0)).sum()),'within_ideal_horizon_depression_pixels':int(band.sum()),'below_ideal_horizon_unknown_pixels':int(unknown.sum()),'source_lookup_rows_in_depression_band_old':int(np.unique(np.floor(u0[band]*H)).size),'source_lookup_rows_in_depression_band_new':int(np.unique(np.floor(u1[band]*H)).size),'actual_old_new_CPU_source_mapping_MAE_255':[a0,a1],'within_depression_band_actual_abs_channel_change':float(np.abs(old[band]-new[band]).mean()),'vertical_adjacent_band_pairs':int(adj.sum()),'actual_vertical_abs_channel_proxy_old_new':[float(D0[adj].mean()) if adj.any() else None,float(D1[adj].mean()) if adj.any() else None],'whole_frame_abs_channel_change':float(np.abs(old-new).mean())}
 reports.append(report)
 # Actual sky visibility + derived angular bands:
 O=np.zeros((h,w,3),np.uint8);O[M]=[75,130,220];O[band]=[241,177,59];O[unknown]=[185,63,139];Image.fromarray(O).save(p/f'cp050-horizon-band-view-{i}.png')
r={'scope':'Actual unchanged geometry sky visibility and independent CPU source texture mapping at whole sky and ideal geometric depression band. Generic source angular lookup verification only; no local weather/photo truth. Below ideal horizon finite source coverage unknown.','source_sky_raw_sha256':hashlib.sha256(raw).hexdigest(),'actual_views':reports}
(d/'cp050-sky-visibility-audit.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps({'views':[dict(view=a['view'],band=a['within_ideal_horizon_depression_pixels'],unknown=a['below_ideal_horizon_unknown_pixels'],rows=[a['source_lookup_rows_in_depression_band_old'],a['source_lookup_rows_in_depression_band_new']],mapping=a['actual_old_new_CPU_source_mapping_MAE_255'],vertical=a['actual_vertical_abs_channel_proxy_old_new']) for a in reports]},indent=2))
