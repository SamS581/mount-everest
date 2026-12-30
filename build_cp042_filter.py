#!/usr/bin/env python3
"""Separate optional analytic footprint-aware filtering of inferred
procedural material terms only. No geometry, source texture, lighting,
atmosphere or actual current condition change. 
"""
from pathlib import Path
import numpy as np,json
p=Path(__file__).parent;d=p/'data'
s=(p/'cp041-curved-template.html').read_text()
# Numerical estimate of stationary lattice-noise spatial mean (not fit to
# any rendered image). Cubic Hermite interpolation over independent uniform
# hash samples approximates theoretical invariant mean and folded moments.
rng=np.random.default_rng(4200);N=400000
T=rng.random((N,3));T=T*T*(3-2*T);u,v,w=T.T
W=np.stack([(1-u)*(1-v)*(1-w),u*(1-v)*(1-w),(1-u)*v*(1-w),u*v*(1-w),(1-u)*(1-v)*w,u*(1-v)*w,(1-u)*v*w,u*v*w],axis=1)
val=np.sum(rng.random((N,8))*W,axis=1);ridge=1-abs(2*val-1)
means={str(q):float(np.mean(ridge**q)) for q in [2.,2.2,2.4,2.9,3.,4.,5.]}
# GLSL functions declared after hash/noise, global per-fragment bounded
# footprint assigned before conditional code. No undefined derivatives in
# branch-specific functions; caller frequency uses upper norm of world
# transform in inverse metres. Smooth fade when nominal sampling footprint
# spans 0.35–1.1 lattice units; approximation (not exact analytic convolution).
marker='vec3 nonPeriodicSnow(vec2 uv,float weight){'
assert s.count(marker)==1
helpers="""
float cp042PixelMetres,cp042DistanceGate;
float cp042Atten(float frequency){
 return cp042DistanceGate*smoothstep(.35,1.10,cp042PixelMetres*frequency);
}
float cp042Noise(vec3 q,float frequency){
 return mix(noise3(q),.5,cp042Atten(frequency));
}
float cp042Ridged(vec3 q,float frequency,float power,float meanValue){
 return mix(pow(1.-abs(2.*noise3(q)-1.),power),meanValue,cp042Atten(frequency));
}
float cp042FBM(vec3 q,float frequency){
 return cp042Noise(q,frequency)*.58+cp042Noise(q*2.07,frequency*2.07)*.26+cp042Noise(q*4.13,frequency*4.13)*.11+cp042Noise(q*8.24,frequency*8.24)*.05;
}
"""
s=s.replace(marker,helpers+marker)
marker='  float rough=fbm(p*.022),snowPatch=fbm(p*.0036);';assert s.count(marker)==1
s=s.replace(marker,'  cp042PixelMetres=max(length(dFdx(p)),length(dFdy(p)));cp042DistanceGate=smoothstep(200.,800.,d);\n'+marker)
# Filter only source-independent procedural distant albedo variability.
# Do not blur actual source image maps, actual scan textures, geographic
# class probabilities, camera silhouette, source terrain or HDR light.
def albedo(k):
 subs={
 'float rough=fbm(p*.022),snowPatch=fbm(p*.0036);':'float rough=cp042FBM(p*.022,.022),snowPatch=cp042FBM(p*.0036,.0036);',
 'float fine=fbm(p*.7);':'float fine=cp042FBM(p*.7,.7);',
 'float roughLayer=noise3(vec3(p.x*.035+p.z*.018,p.y*.143+p.x*.026,p.z*.027));':'float roughLayer=cp042Noise(vec3(p.x*.035+p.z*.018,p.y*.143+p.x*.026,p.z*.027),.150);',
 'float crossRift=pow(1.-abs(2.*noise3(vec3(p.x*.078-p.z*.043,p.y*.05,p.z*.07))-1.),2.2);':f'float crossRift=cp042Ridged(vec3(p.x*.078-p.z*.043,p.y*.05,p.z*.07),.113,2.2,{means["2.2"]:.8f});',
 '.35*(noise3(p*.27)-.5)':'.35*(cp042Noise(p*.27,.27)-.5)',
 'float icyRidge=pow(1.-abs(2.*noise3(vec3(p.x*.057+p.y*.019,p.y*.022,p.z*.065))-1.),2.);':f'float icyRidge=cp042Ridged(vec3(p.x*.057+p.y*.019,p.y*.022,p.z*.065),.070,2.,{means["2.0"]:.8f});',
 'float grit=fbm(p*vec3(3.8,4.2,3.9)),stoneVein=pow(1.-abs(2.*noise3(vec3(p.x*1.4+p.y*.7,p.y*4.3+p.z*.46,p.z*1.5))-1.),5.);':f'float grit=cp042FBM(p*vec3(3.8,4.2,3.9),4.2),stoneVein=cp042Ridged(vec3(p.x*1.4+p.y*.7,p.y*4.3+p.z*.46,p.z*1.5),4.5,5.,{means["5.0"]:.8f});',
 'float stratum=sin(p.y*.075+p.x*.011+p.z*.016+5.*noise3(p*.011))*.5+.5;':'float stratum=mix(sin(p.y*.075+p.x*.011+p.z*.016+5.*cp042Noise(p*.011,.011))*.5+.5,.5,cp042Atten(.025));'
 }
 for a,b in subs.items():assert k.count(a)==1,a;k=k.replace(a,b)
 return k
def normal(k):
 # Existing unfiltered finite-difference procedural normal term at any
 # distance. Zero-mean slope perturbation attenuates to zero, not mean color.
 subs={
 'N=normalize(N-relief*(.28+.20*vf)*(1.-rockySlope*.6));':'N=normalize(N-relief*(.28+.20*vf)*(1.-rockySlope*.6)*(1.-cp042Atten(.09)));',
 'float warp=(noise3(q*.017)-.5)*2.3;':'float warp=(cp042Noise(q*.017,.017)-.5)*2.3;',
 'float a=noise3(vec3(q.x*.069+q.y*.033,q.y*.083+q.z*.064+warp,q.z*.05));':f'float a=cp042Ridged(vec3(q.x*.069+q.y*.033,q.y*.083+q.z*.064+warp,q.z*.05),.125,2.,{means["2.0"]:.8f});',
 'float b=noise3(vec3(q.x*.105-q.z*.063,q.y*.027+warp,q.z*.09));':f'float b=cp042Ridged(vec3(q.x*.105-q.z*.063,q.y*.027+warp,q.z*.09),.135,2.,{means["2.0"]:.8f});',
 'float c=noise3(q*.21);':'float c=cp042Noise(q*.21,.21);',
 'return 1.45*pow(1.-abs(2.*a-1.),2.)+1.7*pow(1.-abs(2.*b-1.),2.0)+.70*c;':'return 1.45*a+1.7*b+.70*c;'
 }
 for a,b in subs.items():assert k.count(a)==1,a;k=k.replace(a,b)
 return k
for label,src in [('albedo-diag',albedo(s)),('normal-diag',normal(s)),('filtered',normal(albedo(s)))]:
 (p/f'cp042-{label}-template.html').write_text(src)
rep={'scope':'Analytic approximate footprint filtering of inferred material variability only; actual atlas/geometry/light/atmosphere unchanged. Diagnostic highres references are not photos or ground truth.',
 'mean_estimation_method':'400000 deterministic samples of cubic-Hermite independently uniform hash interpolation (seed4200), no fitted rendered images','noise_mean':float(val.mean()),'ridged_spatial_means':means,
 'world_space_footprint':'max length dFdx(p),dFdy(p), evaluated once before branches','atten_lattice_units':[.35,1.1],'distance_gate_m':[200,800],'albedo_terms':['fbm rough/snowPatch/fine','rockySlope stratum/crossRift','icyRidge','procedural grit/veins'],'normal_terms':['unfiltered procedural finite difference relief','rockRelief components with source-independent frequency bounds']}
(d/'cp042-filter-design.json').write_text(json.dumps(rep,indent=2)+'\n');print(rep)
