#!/usr/bin/env python3
"""CP029 physical generic clear-day single scattering. No actual weather."""
import numpy as np, json,hashlib,base64
from pathlib import Path
r=Path(__file__).parent;d=r/'data';rng=np.random.default_rng(29029)
R=6371000.;top=100000.;Hr=8000.;Hm=1200.;BR=np.array([5.802,13.558,33.1])*1e-6;BM=np.ones(3)*2.8e-6;ME=np.ones(3)*3.2e-6;g=.78
alts=[4000.,5500.,7000.,9000.];sun=np.array([json.loads((d/'lod-report.json').read_text())['sun_east_up_south'],json.loads((d/'west-vista-material.json').read_text())['sun_east_up_south']],float)
sun/=np.linalg.norm(sun,axis=1,keepdims=True)
def sunT(h,mu):
 mu=np.maximum(mu,.06);return np.exp(-(np.exp(-h/Hr)*Hr/mu)[...,None]*BR-(np.exp(-h/Hm)*Hm/mu)[...,None]*ME)
def phase(mu):return 3*(1+mu**2)/(16*np.pi),(1-g*g)/(4*np.pi*np.maximum(1+g*g-2*g*mu,1e-9)**1.5)
def sky(v,S,h,count):
 # Spherical path. Quadratic sample spacing resolves dense lower air
 # even on long near-horizontal ray; no actual surrounding clouds.
 a=R+h;mu=np.clip(v[:,1],0,1);D=-a*mu+np.sqrt((a*mu)**2+(R+top)**2-a*a);nu=v@S;pr,pm=phase(nu)
 B=np.zeros((len(v),3));tr=np.zeros(len(v));tm=np.zeros(len(v))
 for i in range(count):
  a0=(i/count)**2;a1=((i+1)/count)**2;t=(a0+a1)*D*.5;ds=(a1-a0)*D
  rr=np.sqrt(a*a+t*t+2*a*t*mu);alt=rr-R;sm=(a*S[1]+t*nu)/rr
  dr=np.exp(-np.maximum(alt,0)/Hr)*ds;dm=np.exp(-np.maximum(alt,0)/Hm)*ds
  vT=np.exp(-(tr+dr*.5)[:,None]*BR-(tm+dm*.5)[:,None]*ME);sT=sunT(alt,sm)
  B+=vT*sT*(dr[:,None]*BR*pr[:,None]+dm[:,None]*BM*pm[:,None]);tr+=dr;tm+=dm
 return B
W,H=128,64;az=(np.arange(W)+.5)*2*np.pi/W-np.pi;el=(np.arange(H)+.5)*np.pi/(2*H);A,E=np.meshgrid(az,el);V=np.stack([np.sin(A)*np.cos(E),np.sin(E),-np.cos(A)*np.cos(E)],-1).reshape(-1,3)
omega=(np.cos(E)*2*np.pi/W*np.pi/(2*H)).ravel()
def norm(v):return v/np.linalg.norm(v,axis=-1,keepdims=True)
def basis(v):
 x,y,z=v.T;return np.stack([np.ones(len(x)),x,y,z,x*y,y*z,z*x,x*x-z*z,3*y*y-1],-1)
# Uniform directions on the sphere for fitting; independent holdout.
train=norm(rng.normal(size=(260,3)));held=norm(rng.normal(size=(120,3)))
def irradiance(normals,space):
 return (np.maximum(normals@V.T,0)*omega)@space
def error(a,b):return {'mean_abs':float(np.mean(abs(a-b))),'relative_l1':float(np.sum(abs(a-b))/np.sum(abs(a))),'p95_abs':float(np.quantile(abs(a-b),.95))}
skyarr=[];coeff=[];scores=[]
for i,S in enumerate(sun):
 for h in alts:
  radiance=sky(V,S,h,48);skyarr.append(radiance.reshape(H,W,3))
  truth=irradiance(train,radiance);q=np.linalg.lstsq(basis(train),truth,rcond=None)[0];coeff.append(q)
  heldTruth=irradiance(held,radiance);pred=np.maximum(0,basis(held)@q)
  test=norm(np.column_stack([rng.normal(size=144),abs(rng.normal(size=144)),rng.normal(size=144)]));a=sky(test,S,h,96);b=sky(test,S,h,48)
  scores.append({'solar_mode':i,'alt_m':h,'sky_quadrature_48_vs_96':error(a,b),'held_irradiance_sh9':error(heldTruth,pred),'zenith_irradiance':irradiance(np.array([[0,1,0.]]),radiance)[0].tolist()})
# Gray-card physical exposure from a fixed ideal horizontal scene at 5500m,
# solar elevation 45° (not from a photo or either candidate image).
Sref=np.array([0,np.sqrt(.5),np.sqrt(.5)]);sk=sky(V,Sref,5500,48)
ref=(sunT(5500.,Sref[1])*Sref[1]+irradiance(np.array([[0,1,0.]]),sk)[0])
exposure=1/float(np.dot(ref,[.2126,.7152,.0722]))
L=np.concatenate(skyarr,axis=0);scale=float(L.max()*1.02);raw=np.rint(np.sqrt(np.clip(L/scale,0,1))*255).astype(np.uint8)
decoded=(raw/255.)**2*scale;packErr=error(L,decoded)
asset={'width':W,'height':H*len(alts)*len(sun),'band_height':H,'altitudes_m':alts,'scale':scale,'encoding':'sqrt(linear relative radiance/scale); RGB8; row0 horizon, per-band zenith at final row, source sun mode then altitude','b64':base64.b64encode(raw.tobytes()).decode(),'sha256':hashlib.sha256(raw.tobytes()).hexdigest()}
(d/'cp029-clear-sky.json').write_text(json.dumps(asset,separators=(',',':'))+'\n')
# Finite-path error check for the 4-step shader terrain approximation,
# using independent actual geometric distances/elevations.
def segment(h0,h1,dist,nu,S,count):
 nr=np.zeros(len(dist));nm=np.zeros(len(dist));L=np.zeros((len(dist),3));pr,pm=phase(nu);ds=dist/count
 for i in range(count):
  h=h0+(h1-h0)*(i+.5)/count
  dr=np.exp(-h/Hr)*ds;dm=np.exp(-h/Hm)*ds;T=np.exp(-(nr+dr*.5)[:,None]*BR-(nm+dm*.5)[:,None]*ME)
  L+=T*sunT(h,S[1])*(dr[:,None]*BR*pr[:,None]+dm[:,None]*BM*pm[:,None]);nr+=dr;nm+=dm
 return np.exp(-nr[:,None]*BR-nm[:,None]*ME),L
h0=rng.uniform(4250,7500,300);h1=rng.uniform(4250,9000,300);dist=rng.uniform(500,42000,300);nu=rng.uniform(-1,1,300);T0,L0=segment(h0,h1,dist,nu,sun[0],64);T1,L1=segment(h0,h1,dist,nu,sun[0],4)
report={'scope':'Generic clear-day single scattering, no local weather measurement, physical RGB approximation, no ozone or multiple scattering. Terrain/selected geometry unchanged.','source_sun_directions':sun.tolist(),'altitude_nodes_m':alts,'model':{'earth_radius_m':R,'atmosphere_top_m':top,'rayleigh_scale_height_m':Hr,'mie_scale_height_m':Hm,'rayleigh_rgb_per_m':BR.tolist(),'mie_rgb_scattering_per_m':BM.tolist(),'mie_rgb_extinction_per_m':ME.tolist(),'mie_HG_g':g},'sky_and_independent_irradiance_checks':scores,'sky_encoding_error':packErr,'held_finite_path_300_transmittance':error(T0,T1),'held_finite_path_300_scatter':error(L0,L1),'gray_card_reference_horizontal_irradiance':ref.tolist(),'fixed_exposure':exposure,'highlight_shoulder_start':.65,'coefficients':np.asarray(coeff).tolist(),'source_asset_sha256':asset['sha256']}
(d/'cp029-atmosphere-report.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({k:v for k,v in report.items() if k!='coefficients'},indent=2))
