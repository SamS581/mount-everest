#!/usr/bin/env python3
"""Physical clear sky/light candidate on exact selected geometry."""
from pathlib import Path
import json,base64,numpy as np
p=Path(__file__).parent;d=p/'data';a=json.loads((d/'cp029-atmosphere-report.json').read_text());lut=json.loads((d/'cp029-clear-sky.json').read_text());s=(p/'cp022-day-template.html').read_text()
# One broad lower-hemisphere Lambertian bounce from earlier selected
# two-date *approximate incidence-corrected* spectral proxy, not measured
# local albedo. No location-specific reflection/terrain changes.
q=json.loads((d/'west-spectral-material.json').read_text());decode=lambda v:np.frombuffer(base64.b64decode(v['b64']),np.uint8).reshape(v['height'],v['width'],3)/255.
m=decode(q['mask']);rgb=decode(q['tint']);avg=rgb[m[:,:,2]>.55].mean(0)
B=lambda v:'vec3('+','.join(f'{x:.10f}' for x in v)+')'
common=f'''
const vec3 betaR29=vec3(0.000005802,0.000013558,0.0000331);
const vec3 betaM29=vec3(0.0000028);
const vec3 extM29=vec3(0.0000032);
const float exposure29={a['fixed_exposure']:.10f};
const float pi29=3.14159265;
vec3 directSun29(float h,float mu){{
  float r=exp(-max(h,0.)/8000.)*8000./max(mu,.06),m=exp(-max(h,0.)/1200.)*1200./max(mu,.06);
  return exp(-betaR29*r-extM29*m);
}}
vec2 altitudeBand29(float h){{
 if(h<=5500.)return vec2(0.,clamp((h-4000.)/1500.,0.,1.));
 if(h<=7000.)return vec2(1.,(h-5500.)/1500.);
 return vec2(2.,clamp((h-7000.)/2000.,0.,1.));
}}
vec3 display29(vec3 linearEnergy){{
 vec3 x=max(vec3(0.),linearEnergy*exposure29);
 vec3 shoulder=vec3(.65)+.35*(1.-exp(-max(x-vec3(.65),vec3(0.))/.35));
 x=mix(x,shoulder,step(vec3(.65),x));
 return clamp(mix(12.92*x,1.055*pow(max(x,vec3(0.)),vec3(1./2.4))-.055,step(vec3(.0031308),x)),0.,1.);
}}
'''
skyStart=s.index('in vec2 q;out vec4 color;');skyEnd=s.index('const terrain=prog',skyStart)
sky='''
in vec2 q;out vec4 color;uniform vec3 F,R,U,S,E;uniform float A,T,VistaMode;uniform sampler2D HdrSky;
''' + common + f'''
vec3 skySample29(vec3 ray,float h){{
 float az=atan(ray.x,-ray.z)/(2.*pi29)+.5;
 float elev=asin(clamp(ray.y,0.,1.))/(.5*pi29);
 vec2 ad=altitudeBand29(h);float k=ad.x+4.*step(.5,VistaMode);
 float v=clamp(elev*{lut['band_height']:.1f},.5,{lut['band_height']-.5:.1f});
 vec3 a=texture(HdrSky,vec2(az,(v+k*{lut['band_height']:.1f})/{lut['height']:.1f})).rgb;
 vec3 b=texture(HdrSky,vec2(az,(v+(k+1.)*{lut['band_height']:.1f})/{lut['height']:.1f})).rgb;
 return mix(a*a,b*b,ad.y)*{lut['scale']:.10f};
}}
void main(){{
 vec3 ray=normalize(F+R*q.x*A*T+U*q.y*T);
 vec3 L=skySample29(ray,E.y+5000.);
 // Solar disk only, not baked sky or unmeasured weather.
 L+=directSun29(E.y+5000.,S.y)*10.*smoothstep(.999982,.999994,dot(ray,S));
 color=vec4(display29(L*pi29),1.);
}}\x60);
'''
s=s[:skyStart]+sky+s[skyEnd:]
needle='float hash(vec3 x)'
code=common+'\nconst vec3 coeff29[72]=vec3[72]('+','.join(B(q) for q in np.asarray(a['coefficients']).reshape(-1,3))+');\n'
code+='''
vec3 shBand29(vec3 n,int k){
 float x=n.x,y=n.y,z=n.z;int j=k*9;
 return max(vec3(0.),coeff29[j]+coeff29[j+1]*x+coeff29[j+2]*y+coeff29[j+3]*z+coeff29[j+4]*x*y+coeff29[j+5]*y*z+coeff29[j+6]*z*x+coeff29[j+7]*(x*x-z*z)+coeff29[j+8]*(3.*y*y-1.));
}
vec3 skyIrr29(vec3 n,float h,float west){
 vec2 q=altitudeBand29(h);int k=int(q.x)+4*int(step(.5,west));
 return mix(shBand29(n,k),shBand29(n,k+1),q.y);
}
vec3 atmosphere29(vec3 physicalEnergy,vec3 p,vec3 eye,vec3 sun){
 vec3 ray=normalize(p-eye);float dist=length(p-eye),nu=dot(ray,sun),g=.78;
 float pr=3.*(1.+nu*nu)/(16.*pi29);
 float pm=(1.-g*g)/(4.*pi29*pow(max(.0001,1.+g*g-2.*g*nu),1.5));
 float ds=dist/4.,r=0.,m=0.;vec3 L=vec3(0.);
 for(int i=0;i<4;i++){
   float frac=(float(i)+.5)/4.;
   float alt=mix(eye.y,p.y,frac)+5000.;
   float R=exp(-max(alt,0.)/8000.)*ds,M=exp(-max(alt,0.)/1200.)*ds;
   vec3 T=exp(-betaR29*(r+.5*R)-extM29*(m+.5*M));
   L+=T*directSun29(alt,sun.y)*(betaR29*R*pr+betaM29*M*pm);
   r+=R;m+=M;
 }
 vec3 transmitted=exp(-betaR29*r-extM29*m);
 return transmitted*physicalEnergy+pi29*L;
}
'''
s=s.replace(needle,code+needle,1)
start=s.index('  vec3 solar=mix(');end=s.index('  // Small diffuse surrounding',start)
s=s[:start]+f'''
  // Linked clear-sky physical direct solar and cosine-integrated sky.
  // Approximate first ground bounce in below-horizon hemisphere, based
  // on broad earlier source reflectance proxy (not measured local albedo).
  vec3 solar=directSun29(alt,S.y);
  vec3 skyIrr=skyIrr29(N,alt,VistaMode);
  vec3 horiz=skyIrr29(vec3(0.,1.,0.),alt,VistaMode)+solar*max(S.y,0.);
  vec3 bounce={B(avg)}*horiz*(1.-clamp(N.y,-1.,1.))*.5;
  vec3 energy=clamp(albedo,0.,1.)*((skyIrr+bounce)*skyVisibility+solar*direct);
''' + s[end:]
# Existing approximate environment reflection and ice sheen stay bounded;
# replace display-space haze by shared physically linked radiance path.
start=s.index('  vec3 rgb=pow(energy/');end=s.index('  color=vec4(clamp(rgb',start)
s=s[:start]+'''  vec3 rgb=display29(atmosphere29(energy,p,E,S));
'''+s[end:]
(p/'cp029-clear-template.html').write_text(s)
(d/'cp029-shader-report.json').write_text(json.dumps({'source_approximate_regional_lower_hemisphere_mean':avg.tolist(),'source_pixels':int((m[:,:,2]>.55).sum()),'scope':'Generic one-ground-bounce Lambertian approximation; no measured local sky/reflectance or true multiple ray tracing. Geometry and source materials untouched except bound reflectance to physical [0,1].'},indent=2)+'\n')
