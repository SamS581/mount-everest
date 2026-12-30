#!/usr/bin/env python3
"""One scientific spectral correction. CIE data + derived tables CC BY-SA4.0."""
import numpy as np,json,base64,hashlib
from pathlib import Path
r=Path(__file__).parent;d=r/'data';q=json.loads((d/'cp029-atmosphere-report.json').read_text());rng=np.random.default_rng(29030)
R=6371000.;top=100000.;Hr=8000.;Hm=1200.;g=.78;alts=q['altitude_nodes_m'];sun=np.asarray(q['source_sun_directions'])
path=d/'CIE_xyz_1931_2deg.csv';assert hashlib.sha256(path.read_bytes()).hexdigest()=='fa663e3535a7e0763a745993a1f0a192eb0275ac46ad2d1befd7626841e713c1'
cie=np.loadtxt(path,delimiter=',');wl=cie[:,0];cmf=cie[:,1:]
# Standard solar effective temperature blackbody approximate spectrum,
# Bradford adaptation from source solar white to sRGB D65, no photo fit.
spd=wl**-5/np.expm1(1.438776877e7/(wl*5778.));X=spd[:,None]*cmf;X/=X[:,1].sum();white=X.sum(0)
M=np.array([[3.2404542,-1.5371385,-.4985314],[-.9692660,1.8760108,.0415560],[.0556434,-.2040259,1.0572252]])
Brad=np.array([[.8951,.2664,-.1614],[-.7502,1.7135,.0367],[.0389,-.0685,1.0296]])
A=np.linalg.inv(Brad)@np.diag((Brad@np.array([.95047,1.,1.08883]))/(Brad@white))@Brad
Wfull=X@(M@A).T
Wfull/=Wfull.sum(0) # neutral solar white numerical normalization
# Group 30nm windows with observer/solar-weighted representative wavelength.
# Integral source weights exact; select representative wavelength solely
# from source standard/color sensitivity, not photos.
waves=[];weights=[]
for lo in range(360,831,30):
 m=(wl>=lo)&(wl<lo+30);w=np.abs(Wfull[m]).sum(1);waves.append(float(np.sum(w*wl[m])/max(w.sum(),1e-18)));weights.append(Wfull[m].sum(0))
waves=np.asarray(waves);weights=np.asarray(weights)
def coeff(w):return 5.802e-6*(680./w)**4,2.8e-6*(550./w)**1.3,3.2e-6*(550./w)**1.3
def phase(mu):return 3*(1+mu**2)/(16*np.pi),(1-g*g)/(4*np.pi*np.maximum(1+g*g-2*g*mu,1e-9)**1.5)
def sunT(h,mu,BR,ME):
 mu=np.maximum(mu,.06);return np.exp(-(np.exp(-np.maximum(h,0)/Hr)*Hr/mu)[...,None]*BR-(np.exp(-np.maximum(h,0)/Hm)*Hm/mu)[...,None]*ME)
def sky(v,S,h,count,waves,weights):
 BR,BM,ME=coeff(waves);a=R+h;mu=np.clip(v[:,1],0,1);D=-a*mu+np.sqrt((a*mu)**2+(R+top)**2-a*a);nu=v@S;pr,pm=phase(nu)
 L=np.zeros((len(v),len(waves)));tr=np.zeros(len(v));tm=np.zeros(len(v))
 for i in range(count):
  a0=(i/count)**2;a1=((i+1)/count)**2;t=(a0+a1)*D*.5;ds=(a1-a0)*D
  rr=np.sqrt(a*a+t*t+2*a*t*mu);alt=rr-R;sm=(a*S[1]+t*nu)/rr
  dr=np.exp(-np.maximum(alt,0)/Hr)*ds;dm=np.exp(-np.maximum(alt,0)/Hm)*ds
  vT=np.exp(-(tr+dr*.5)[:,None]*BR-(tm+dm*.5)[:,None]*ME);sT=sunT(alt,sm,BR,ME)
  L+=vT*sT*(dr[:,None]*BR*pr[:,None]+dm[:,None]*BM*pm[:,None]);tr+=dr;tm+=dm
 return L@weights
W,H=128,64;az=(np.arange(W)+.5)*2*np.pi/W-np.pi;el=(np.arange(H)+.5)*np.pi/(2*H);A,E=np.meshgrid(az,el);V=np.stack([np.sin(A)*np.cos(E),np.sin(E),-np.cos(A)*np.cos(E)],-1).reshape(-1,3);omega=(np.cos(E)*2*np.pi/W*np.pi/(2*H)).ravel()
def norm(v):return v/np.linalg.norm(v,axis=-1,keepdims=True)
def basis(v):
 x,y,z=v.T;return np.stack([np.ones(len(x)),x,y,z,x*y,y*z,z*x,x*x-z*z,3*y*y-1],-1)
train=norm(rng.normal(size=(260,3)));held=norm(rng.normal(size=(120,3)))
def irradiance(normals,space):return (np.maximum(normals@V.T,0)*omega)@space
def err(a,b):return {'MAE':float(np.mean(abs(a-b))),'relative_L1':float(np.sum(abs(a-b))/max(np.sum(abs(a)),1e-14))}
skyarr=[];sh=[];sc=[];neg=0
for i,S in enumerate(sun):
 for h in alts:
  L0=sky(V,S,h,48,waves,weights);neg+=int(np.sum(L0<0));L=np.maximum(L0,0);skyarr.append(L.reshape(H,W,3));fit=np.linalg.lstsq(basis(train),irradiance(train,L),rcond=None)[0];sh.append(fit)
  test=norm(np.column_stack([rng.normal(size=96),abs(rng.normal(size=96)),rng.normal(size=96)]));truth=sky(test,S,h,96,wl,Wfull);approx=sky(test,S,h,48,waves,weights)
  sc.append({'solar_mode':i,'alt_m':h,'held_grouped_vs_1nm_full_spectral_sky':err(truth,approx),'held_SH_normal_irradiance':err(irradiance(held,L),np.maximum(basis(held)@fit,0))})
# Recompute same physical grey-card condition under revised spectrum,
# no change to neutral scene-exposure rule or highlight shoulder.
BR,BM,ME=coeff(waves);sr=np.array([0,np.sqrt(.5),np.sqrt(.5)]);Lref=np.maximum(sky(V,sr,5500,48,waves,weights),0);ref=(sunT(5500.,sr[1],BR,ME)@weights)*sr[1]+irradiance(np.array([[0,1,0.]]),Lref)[0];exposure=1/float(np.dot(ref,[.2126,.7152,.0722]))
L=np.concatenate(skyarr,axis=0);scale=float(L.max()*1.02);raw=np.rint(np.sqrt(np.clip(L/scale,0,1))*255).astype(np.uint8)
asset={'width':W,'height':H*len(alts)*len(sun),'band_height':H,'altitudes_m':alts,'scale':scale,'encoding':'sqrt(linear colorimetric relative radiance/scale), CC BY-SA4.0 derived data','b64':base64.b64encode(raw.tobytes()).decode(),'sha256':hashlib.sha256(raw.tobytes()).hexdigest(),'attribution':'CIE 2019 DOI:10.25039/CIE.DS.xvudnb9b, CC BY-SA4.0, modified via 5778K Planck spectrum and physical scattering integration.'};(d/'cp029-spectral-sky.json').write_text(json.dumps(asset,separators=(',',':'))+'\n')
# Independent finite ray validation: actual spectral white transport
# approximation (for RGB surface energy, true reflectance spectra unknown).
def segment(h0,h1,dist,nu,S,count,waves,weights):
 br,bm,me=coeff(waves);nr=np.zeros(len(dist));nm=np.zeros(len(dist));L=np.zeros((len(dist),len(waves)));pr,pm=phase(nu);ds=dist/count
 for i in range(count):
  h=h0+(h1-h0)*(i+.5)/count;dr=np.exp(-h/Hr)*ds;dm=np.exp(-h/Hm)*ds;T=np.exp(-(nr+dr*.5)[:,None]*br-(nm+dm*.5)[:,None]*me)
  L+=T*sunT(h,S[1],br,me)*(dr[:,None]*br*pr[:,None]+dm[:,None]*bm*pm[:,None]);nr+=dr;nm+=dm
 return np.exp(-nr[:,None]*br-nm[:,None]*me)@weights,L@weights
h0=rng.uniform(4250,7500,300);h1=rng.uniform(4250,9000,300);dist=rng.uniform(500,42000,300);nu=rng.uniform(-1,1,300);T0,L0=segment(h0,h1,dist,nu,sun[0],64,wl,Wfull);T1,L1=segment(h0,h1,dist,nu,sun[0],4,waves,weights)
rep={'observer_source':'CIE 2019 DOI:10.25039/CIE.DS.xvudnb9b','observer_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'data_license':'CC BY-SA4.0, modified spectral derived data separately licensed','source_solar_white_XYZ':white.tolist(),'neutral_white_group_integral_RGB':weights.sum(0).tolist(),'Bradford_adaptation_to_D65':True,'source_spectrum':'5778K Planck approximation, no local measured spectrum','group_wavelengths_nm':waves.tolist(),'group_RGB_weights':weights.tolist(),'group_rayleigh_per_m':BR.tolist(),'group_mie_scatter_per_m':BM.tolist(),'group_mie_extinction_per_m':ME.tolist(),'altitude_nodes_m':alts,'source_sun_directions':sun.tolist(),'sky_checks':sc,'clamped_negative_sky_RGB_values':neg,'sky_RGB_values':int(L.size),'encoded_sky':err(L,(raw/255.)**2*scale),'held_path_300_transmittance':err(T0,T1),'held_path_300_scatter':err(L0,L1),'gray_card_reference_horizontal_irradiance':ref.tolist(),'fixed_exposure':exposure,'highlight_shoulder_start':.65,'coefficients':np.asarray(sh).tolist(),'qualification':'Generic single scattering spectrum and one surface bounce, approximating neutral spectral transmission for unknown surface spectra; no appearance optimization to held photos or measured local weather.'}
(d/'cp029-spectral-report.json').write_text(json.dumps(rep,indent=2)+'\n');print(json.dumps({k:v for k,v in rep.items() if k not in ['coefficients','group_RGB_weights']},indent=2))
