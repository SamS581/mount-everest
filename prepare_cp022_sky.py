#!/usr/bin/env python3
"""Generic CC0 pure-sky radiance, oriented to existing illustrative suns.
Not a local Everest image/weather capture. Geometry and existing shadow
direction unchanged. Only source sky directions; no horizon photograph."""
import json,hashlib,base64,math,sys
from pathlib import Path
import numpy as np
from scipy.ndimage import map_coordinates
from PIL import Image
root=Path(__file__).parent;cache=root/'data/hdr-sky-cache'
def read_hdr(p):
 with p.open('rb') as f:
  header=[]
  while True:
   b=f.readline()
   if not b:raise ValueError('incomplete HDR')
   if b==b'\n':break
   header.append(b)
  orient=f.readline().split();assert orient[0]==b'-Y' and orient[2]==b'+X'
  H,W=int(orient[1]),int(orient[3]);a=np.empty((H,W,4),np.uint8)
  for y in range(H):
   h=f.read(4);assert h[:2]==b'\x02\x02' and h[2]*256+h[3]==W
   for k in range(4):
    i=0
    while i<W:
     b=f.read(1)[0]
     if b>128:
      n=b-128;a[y,i:i+n,k]=f.read(1)[0]
     else:
      n=b;a[y,i:i+n,k]=np.frombuffer(f.read(n),np.uint8)
     i+=n
    assert i==W
 e=a[:,:,3:4].astype(np.int32);return np.where(e>0,a[:,:,:3].astype(np.float32)*np.exp2(e-136),0.)
def unit(v):return np.asarray(v)/np.linalg.norm(v)
def directions(w,h,hemisphere=True):
 az=(np.arange(w)+.5)/w*2*np.pi-np.pi
 el=(1-(np.arange(h)+.5)/h)*np.pi/2 if hemisphere else (.5-(np.arange(h)+.5)/h)*np.pi
 A,E=np.meshgrid(az,el)
 return np.stack([np.sin(A)*np.cos(E),np.sin(E),-np.cos(A)*np.cos(E)],axis=-1),A,E
def make(name,S):
 p=cache/(name+'_2k.hdr');hdr=read_hdr(p);H,W=hdr.shape[:2];lum=hdr@np.array([.2126,.7152,.0722]);d,A,E=directions(W,H,False)
 mx=np.argmax(lum);u=np.unravel_index(mx,lum.shape)
 # Find weighted core solar centroid (brightest pixels only, solar disc)
 core=(lum>lum.max()*.1)&(E>0);sourceSun=unit(np.sum(d[core]*lum[core,None],axis=0))
 sa=math.atan2(sourceSun[0],-sourceSun[2]);se=math.asin(sourceSun[1]);ta=math.atan2(S[0],-S[2]);te=math.asin(S[1])
 # Horizon-preserving latitude interpolation, azimuth rotation; the
 # angular resampling intentionally reorients generic weather.
 outW,outH=1024,256;D,TA,TE=directions(outW,outH);AA=((TA-ta+sa+np.pi)%(2*np.pi))-np.pi
 EE=np.where(TE<=te,TE*se/te,se+(TE-te)*(np.pi/2-se)/(np.pi/2-te))
 xx=(AA+np.pi)/(2*np.pi)*W-.5;yy=(.5-EE/np.pi)*H-.5
 wrap=np.concatenate([hdr[:,-1:],hdr,hdr[:,:1]],axis=1)
 sky=np.stack([map_coordinates(wrap[:,:,k],[yy,xx+1],order=1,mode='nearest') for k in range(3)],axis=-1)
 # Integrate raw source solar disk around peak, excluding it from
 # diffuse hemisphere. Exact solid-angle weights, no pseudo intensity.
 cosang=d@sourceSun;omega=(2*np.pi/W)*(np.pi/H)*np.cos(E);solar=(cosang>math.cos(math.radians(2.2)))&(E>0)
 direct=np.sum(hdr[solar]*omega[solar,None],axis=0)
 # Remove the source sun before computing diffuse; interpolate upper
 # cap diffuse map from neighboring angular annulus.
 srcSkyLum=sky@np.array([.2126,.7152,.0722]);sunAngles=D@S;mask=sunAngles>math.cos(math.radians(2.5));ring=(sunAngles>math.cos(math.radians(4.0)))&~mask
 diffuse=sky.copy();diffuse[mask]=np.median(sky[ring],axis=0)
 weights=(2*np.pi/outW)*(np.pi/2/outH)*np.cos(TE)
 # Six cosine-integrated directional normals plus zenith-normal reference.
 # Irradiance approximation via signed normal axis weights, checked against
 # direct numerical integration on reserved hemisphere normals.
 axes=np.array([[1,0,0],[-1,0,0],[0,1,0],[0,-1,0],[0,0,1],[0,0,-1]],float)
 def integral(n):return np.sum(diffuse*np.maximum(D@n,0)[...,None]*weights[...,None],axis=(0,1))
 true=np.array([integral(n) for n in axes])
 # Physical relative normalization preserving illustrative exposure:
 # flat lit diffuse+direct = 1.15 luminance units (same broad scale as CP019).
 baseSky=np.array([.52,.73,1.])*.35 if 'kloofendal' in name else np.array([.44,.65,.93])*.29
 baseSun=(np.array([1.2,1.10,.96]) if 'kloofendal' in name else np.array([1.40,1.26,1.09]))*S[1]
 target=float((baseSky+baseSun)@np.array([.2126,.7152,.0722]));norm=target/float((true[2]+direct*S[1])@np.array([.2126,.7152,.0722]));direct*=norm;true*=norm
 # Sky mapping from source radiance in same relative energy units;
 # tone mapping uses the existing scene compression, no holdout fit.
 # diffuse sky visibility has its own source angular distribution, not
 # a copied landscape: source assets are pure sky and only upper hemisphere.
 energy=sky*norm*np.pi
 rgb=np.power(energy/(energy+(.26 if 'kloofendal' in name else .19)),.87)
 # Generic HDR camera exposure can yield extreme sky/lit-snow balance;
 # keep same physically scaled directional source and allow scene-wide
 # display exposure, no per-image color-match to held photographs.
 sky8=np.uint8(np.clip(rgb,0,1)*255+.5)
 rng=np.random.default_rng(227);held=unit([1,0,0]);normals=rng.normal(size=(64,3));normals[:,1]=abs(normals[:,1]);normals/=np.linalg.norm(normals,axis=1,keepdims=True)
 exact=np.array([integral(n)*norm for n in normals]);basis=np.maximum(normals@axes.T,0.)**2;pred=basis@true
 err=float(np.abs(exact-pred).mean())
 def B(n):
  x,y,z=np.asarray(n).T;return np.stack([np.ones_like(x),x,y,z,x*y,y*z,z*x,x*x-z*z,3*y*y-1],axis=-1)
 ii=np.arange(96);y=1-2*(ii+.5)/96;az=ii*np.pi*(3-np.sqrt(5));r=np.sqrt(1-y*y);training=np.stack([r*np.sin(az),y,r*np.cos(az)],axis=1)
 fit=np.array([integral(n)*norm for n in training]);coeff=np.linalg.lstsq(B(training),fit,rcond=None)[0];heldPred=np.maximum(0,B(normals)@coeff);sherr=float(np.abs(exact-heldPred).mean())
 report={'asset':name,'credit':'Greg Zaal (original / photography), Jarod Guest (sky edits / processing)','license':'CC0 1.0 https://polyhaven.com/license','page':'https://polyhaven.com/a/'+name,'url':'https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/2k/'+p.name,'source_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'source_bytes':p.stat().st_size,'source_dimensions':[W,H],'source_sun_elevation_deg':math.degrees(se),'existing_target_sun_elevation_deg':math.degrees(te),'source_sun_azimuth_deg':math.degrees(sa),'target_sun_azimuth_deg':math.degrees(ta),'source_normalization':norm,'solar_rgb':direct.tolist(),'diffuse_axes':true.tolist(),'held_64_normal_irradiance_mae':err,'held_mean_exact':float(exact.mean()),'sh_coefficients':coeff.tolist(),'held_64_normal_sh_mae':sherr,'exposure_target_luma':target,'upper_hemisphere_display_medians':np.median(sky8.reshape(-1,3),axis=0).tolist(),'scope':'Pure sky generic HDRI, no geographic backdrop or exact local weather/time. Reoriented to existing illustrative sun; six-axis approximation. Not measured Everest radiometry.'}
 print(report,flush=True);return sky8,report
names=['kloofendal_48d_partly_cloudy_puresky','qwantani_late_afternoon_puresky']
suns=[unit(json.loads((root/'data/lod-report.json').read_text())['sun_east_up_south']),unit(json.loads((root/'data/west-vista-material.json').read_text())['sun_east_up_south'])] if (root/'data/west-vista-material.json').exists() else [unit(json.loads((root/'data/lod-report.json').read_text())['sun_east_up_south']),unit([-.819,.4047,.4067])]
a,r=zip(*(make(n,S) for n,S in zip(names,suns)));atlas=np.vstack(a);mat={'width':atlas.shape[1],'height':atlas.shape[0],'b64':base64.b64encode(atlas.tobytes()).decode(),'normal':r[0],'vista':r[1]}
(root/'data/cp022-sky-hdr.json').write_text(json.dumps(mat,separators=(',',':'))+'\n')
(root/'data/cp022-sky-acquisition.json').write_text(json.dumps(list(r),indent=2)+'\n')
Image.fromarray(atlas).save(root/'proof/CP022-pure-sky-atlas.png')
