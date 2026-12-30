#!/usr/bin/env python3
"""Scientific spectral color revision; source derived coefficients CC BY-SA4.0."""
from pathlib import Path
import numpy as np,json,re
p=Path(__file__).parent;d=p/'data';q=json.loads((d/'cp029-spectral-report.json').read_text());old=json.loads((d/'cp029-atmosphere-report.json').read_text());a=json.loads((d/'cp029-spectral-sky.json').read_text());b=json.loads((d/'cp029-clear-sky.json').read_text())
s=(p/'cp029-clear-template.html').read_text()
s=s.replace(f"{old['fixed_exposure']:.10f}",f"{q['fixed_exposure']:.10f}").replace(f"{b['scale']:.10f}",f"{a['scale']:.10f}")
B=lambda v:'vec3('+','.join(f'{x:.10f}' for x in v)+')'
s=s.replace('const vec3 coeff29[72]=vec3[72]('+','.join(B(v) for v in np.asarray(old['coefficients']).reshape(-1,3))+');','const vec3 coeff29[72]=vec3[72]('+','.join(B(v) for v in np.asarray(q['coefficients']).reshape(-1,3))+');')
n=len(q['group_wavelengths_nm']);floats=lambda v:','.join(f'{x:.12e}' for x in v)
code=f'''
// CIE 1931 standard observer integrated solar spectral weights; CIE 2019
// DOI:10.25039/CIE.DS.xvudnb9b, CC BY-SA4.0, modified/derived coefficients.
// Standard 5778K modeled solar spectrum, Bradford source white to D65.
// No held-photo color tuning or true local observer data.
const int bands29={n};
const float br29[{n}]=float[{n}]({floats(q['group_rayleigh_per_m'])});
const float bm29[{n}]=float[{n}]({floats(q['group_mie_scatter_per_m'])});
const float me29[{n}]=float[{n}]({floats(q['group_mie_extinction_per_m'])});
const vec3 rgbWeight29[{n}]=vec3[{n}]({','.join(B(v) for v in q['group_RGB_weights'])});
vec3 directSun29(float h,float mu){{
 float r=exp(-max(h,0.)/8000.)*8000./max(mu,.06),m=exp(-max(h,0.)/1200.)*1200./max(mu,.06);
 vec3 c=vec3(0.);for(int k=0;k<bands29;k++)c+=rgbWeight29[k]*exp(-br29[k]*r-me29[k]*m);
 return clamp(c,0.,1.);
}}
'''
pat=r'vec3 directSun29\(float h,float mu\)\{.*?\n\}'
s,n0=re.subn(pat,lambda _:code,s,flags=re.S);assert n0==2,n0
start=s.index('vec3 atmosphere29(');end=s.index('float hash(vec3 x)',start)
s=s[:start]+'''
vec3 atmosphere29(vec3 physicalEnergy,vec3 p,vec3 eye,vec3 sun){
 vec3 ray=normalize(p-eye);float dist=length(p-eye),nu=dot(ray,sun),g=.78;
 float pr=3.*(1.+nu*nu)/(16.*pi29),pm=(1.-g*g)/(4.*pi29*pow(max(.0001,1.+g*g-2.*g*nu),1.5));
 float ds=dist/4.,r=0.,m=0.;float dr[4],dm[4],vr[4],vm[4],sr[4],sm[4];
 for(int i=0;i<4;i++){
   float alt=mix(eye.y,p.y,(float(i)+.5)/4.)+5000.;
   dr[i]=exp(-max(alt,0.)/8000.)*ds;dm[i]=exp(-max(alt,0.)/1200.)*ds;
   vr[i]=r+.5*dr[i];vm[i]=m+.5*dm[i];r+=dr[i];m+=dm[i];
   sr[i]=exp(-max(alt,0.)/8000.)*8000./max(sun.y,.06);
   sm[i]=exp(-max(alt,0.)/1200.)*1200./max(sun.y,.06);
 }
 vec3 Twhite=vec3(0.),scatter=vec3(0.);
 for(int k=0;k<bands29;k++){
  float c=0.;
  for(int i=0;i<4;i++){
   float T=exp(-br29[k]*(vr[i]+sr[i])-me29[k]*(vm[i]+sm[i]));
   c+=T*(br29[k]*dr[i]*pr+bm29[k]*dm[i]*pm);
  }
  scatter+=rgbWeight29[k]*c;Twhite+=rgbWeight29[k]*exp(-br29[k]*r-me29[k]*m);
 }
 // Unknown true terrain reflectance spectra: multiply RGB surface
 // radiance by neutral spectral white transmission, documented approximation.
 return clamp(Twhite,0.,1.)*physicalEnergy+pi29*max(scatter,vec3(0.));
}
'''+s[end:]
(p/'cp029-spectral-template.html').write_text(s)
