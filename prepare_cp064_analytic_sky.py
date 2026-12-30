#!/usr/bin/env /usr/bin/python3
"""Generic clear-air high-altitude low-sun single scattering (source-independent).
No historical weather, location photography or operational route. Own model code.
Generic molecular/aerosol constants follow Bruneton's published reference demo;
CIE observer analytic fit Wyman/Sloan/Shirley JCGT 2013 Eq.4/Table1 coefficients.
 """
from pathlib import Path
import numpy as np, hashlib,json,base64,math
p=Path(__file__).parent;R=6371000.;TOP=R+60000.;AZ=np.deg2rad(70.);EL=np.deg2rad(8.)
S=np.array([np.cos(EL)*np.sin(AZ),np.sin(EL),-np.cos(EL)*np.cos(AZ)])
wl=np.arange(380.,781.,10.)
X=[(.362,442.,.0624,.0374),(1.056,599.8,.0264,.0323),(-.065,501.1,.049,.0382)]
Y=[(.821,568.8,.0213,.0247),(.286,530.9,.0613,.0322)]
Z=[(1.217,437.,.0845,.0278),(.681,459.,.0385,.0725)]
observer=np.column_stack([sum(a*np.exp(-.5*((wl-b)*np.where(wl<b,c,d))**2) for a,b,c,d in terms) for terms in (X,Y,Z)])
rgbmatrix=np.array([[3.2404542,-1.5371385,-.4985314],[-.969266,1.8760108,.041556],[.0556434,-.2040259,1.0572252]])
# Relative blackbody at 5778 K. Normalize TOA irradiance Y=1; no white balance fitting.
solar=wl**-5/np.expm1(1.438776877e7/(wl*5778));solar/=solar@observer[:,1]
ray=1.24062e-6/(wl/1000)**4
mie=np.full(len(wl),.005328/1200.)
g=.8
def depth(r,mu,n):
    r=np.asarray(r);mu=np.asarray(mu)
    b=r*mu;T=-b+np.sqrt(np.maximum(0,b*b+TOP*TOP-r*r))
    disc=b*b-(r*r-R*R);ground=(mu<0)&(disc>=0)
    T=np.where(ground,-b-np.sqrt(np.maximum(0,disc)),T)
    # Midpoint segments, quadratic near observer (also near horizon).
    e=np.linspace(0.,1.,n+1)**2
    ds=T[...,None]*np.diff(e);t=T[...,None]*(e[:-1]+e[1:])/2
    h=np.sqrt(r[...,None]**2+2*b[...,None]*t+t*t)-R
    return np.sum(np.exp(-h/8000)*ds,axis=-1),np.sum(np.exp(-h/1200)*ds,axis=-1),ground
def make_lut(alt,W=128,H=64,n=64):
    # Uniform sin elevation for solid-angle integration. Negative elevations
    # to -0.065 include geometric horizon at model high altitude; no ocean/
    # ground imagery. Below ideal sphere intersection only scattering to ground.
    lo=-.065; hi=1.;mus=lo+(np.arange(H)+.5)*(hi-lo)/H
    az=(np.arange(W)+.5)*2*np.pi/W
    m,a=np.meshgrid(mus,az,indexing='ij')
    dirs=np.stack((np.sqrt(1-m*m)*np.sin(a),m,-np.sqrt(1-m*m)*np.cos(a)),axis=-1).reshape(-1,3)
    rg=R+alt; out=[]
    for i in range(0,len(dirs),96):
        D=dirs[i:i+96];mu=D[:,1];b=rg*mu
        T=-b+np.sqrt(b*b+TOP*TOP-rg*rg);disc=b*b-(rg*rg-R*R);ground=(mu<0)&(disc>=0)
        T=np.where(ground,-b-np.sqrt(np.maximum(0,disc)),T)
        e=np.linspace(0,1,n+1)**2;ds=T[:,None]*np.diff(e);t=T[:,None]*(e[:-1]+e[1:])/2
        P=D[:,None,:]*t[:,:,None]+np.array([0,rg,0]);rr=np.linalg.norm(P,axis=-1);h=rr-R
        dr=np.exp(-h/8000);dm=np.exp(-h/1200)
        vr=np.cumsum(dr*ds,axis=1)-.5*dr*ds;vm=np.cumsum(dm*ds,axis=1)-.5*dm*ds
        sr,sm,blocked=depth(rr,(P@S)/rr,n)
        tr=np.exp(-(vr+sr)[...,None]*ray-(vm+sm)[...,None]*mie)*~blocked[...,None]
        c=D@S;pr=3*(1+c*c)/(16*np.pi);pm=(1-g*g)/(4*np.pi*(1+g*g-2*g*c)**1.5)
        scatter=(dr[...,None]*ray*pr[:,None,None]+dm[...,None]*mie*.9*pm[:,None,None])
        spectral=np.sum(tr*scatter*ds[...,None],axis=1)*solar
        out.append(spectral@observer@rgbmatrix.T)
    raw=np.concatenate(out).reshape(H,W,3);negative=float(np.mean(raw<0));sky=np.maximum(raw,0)
    sr,sm,blocked=depth(rg,np.sin(EL),n*2);assert not blocked
    direct=np.maximum((solar*np.exp(-sr*ray-sm*mie))@observer@rgbmatrix.T,0)
    dw=(hi-lo)/H*2*np.pi/W
    up=dirs[:,1]>0; upper=dirs[up];L=sky.reshape(-1,3)[up]
    # Approximate hemispherical irradiance via 9 real polynomial coefficients on
    # full unit normal domain, constrained only by integrated generic sky data.
    j=np.arange(512);y=1-2*(j+.5)/len(j);phi=j*np.pi*(3-np.sqrt(5))
    normals=np.column_stack([np.sqrt(1-y*y)*np.sin(phi),y,np.sqrt(1-y*y)*np.cos(phi)])
    def basis(v):
        x,y,z=v.T
        return np.column_stack([np.ones(len(v)),x,y,z,x*y,y*z,z*x,x*x-y*y,3*z*z-1])
    E=np.maximum(normals@upper.T,0)@L*dw
    A=basis(normals);coeff=np.linalg.lstsq(A,E,rcond=None)[0]
    residual=np.abs(A@coeff-E)
    # No direct sun radiance in sky LUT; only scattering. Direct disk separate.
    return sky,direct,coeff,dict(altitude_m=alt,hemispherical_up_irradiance_rgb=(np.maximum(upper[:,1],0)@L*dw).tolist(),direct_rgb=direct.tolist(),irradiance_fit_median_rgb=np.median(residual,axis=0).tolist(),irradiance_fit_p95_rgb=np.quantile(residual,.95,axis=0).tolist(),negative_gamut_fraction=negative,max_sky_radiance_rgb=sky.max(axis=(0,1)).tolist(),ground_intersection_angular_mu=-math.sqrt(1-(R/rg)**2))
def main():
    levels=[]
    for altitude in (5000.,6500.,8800.):
        sky,direct,coeff,rep=make_lut(altitude);assert np.isfinite(sky).all() and np.isfinite(direct).all()
        # preserve linear-light coefficients and texture as little-endian float16
        b=sky.astype('<f2').tobytes();levels.append(dict(**rep,irradiance_basis=coeff.tolist(),sky_f16_b64=base64.b64encode(b).decode(),sky_sha256=hashlib.sha256(b).hexdigest()))
        print(rep,flush=True)
    out=dict(scope='Generic clear high-alt physical atmosphere approximation; no historical or present weather, no site photo reproduction. No rendered scene.',sun_azimuth_deg=70,sun_elevation_deg=8,solar_direction=S.tolist(),earth_radius_m=R,model_top_m=TOP-R,wavelength_nm=wl.tolist(),solar_blackbody_K=5778,rayleigh_scale_m=8000,mie_scale_m=1200,mie_ssa=.9,mie_g=g,rayleigh_beta_description='1.24062e-6 / lambda_um^4',mie_extinction_m_inverse=float(mie[0]),sky_grid=dict(width=128,height=64,mu_min=-.065,mu_max=1,coordinates='azimuth clockwise from north, center texels; uniform sine elevation; linear light, solar Y at TOA=1'),levels=levels,numerical_limits=['Single scattering only; no ozone or surface multiple scattering','No local aerosol/weather calibration','Negative linear RGB clipped after spectral integration','No terrain horizons in sky irradiance; direct occlusion separately qualified'],references=['https://jcgt.org/published/0002/02/01/ Eq4/Table1','https://ebruneton.github.io/precomputed_atmospheric_scattering/atmosphere/demo/demo.cc.html generic atmosphere constants','https://ebruneton.github.io/precomputed_atmospheric_scattering/atmosphere/functions.glsl.html transport equations (independent implementation)'])
    (p/'data/cp064-analytic-sky.json').write_text(json.dumps(out,indent=2))
if __name__=='__main__':main()
