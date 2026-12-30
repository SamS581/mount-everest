#!/usr/bin/env python3
"""One frozen bounded optional source contrast and class audit.
Geometry, sky, lighting, prior near materials unchanged."""
from pathlib import Path
p=Path(__file__).parent;s=(p/'cp050-horizon-template.html').read_text()
s=s.replace('uniform sampler2D CP038Mask,HdrSky;','uniform sampler2D CP038Mask,HdrSky,CP053Atlas;')
at='  float fine=fbm(p*.7);'
setup='''  // CP053 dated native optical prior. 2024 optical appearance is
  // separately dated from terrain; no true albedo or present snow estimate.
  vec2 highOptUV=p.xz/10798.94340298695+.5;
  float highOptScope=smoothstep(7000.,8500.,E.y+5000.)*smoothstep(120.,350.,d)*(1.-clamp(kind,0.,1.));
  vec4 highOpt=vec4(.90/1.55,0.,0.,0.);
  if(highOptScope>0. && all(greaterThanEqual(highOptUV,vec2(0.)))&&all(lessThanEqual(highOptUV,vec2(1.)))){
    highOpt=texture(CP053Atlas,highOptUV);
    highOptScope*=smoothstep(0.,.045,min(min(highOptUV.x,1.-highOptUV.x),min(highOptUV.y,1.-highOptUV.y)));
  }else highOptScope=0.;
'''
assert at in s;s=s.replace(at,setup+at)
cl='  snow=mix(snow,highOpt.b,highOptScope*smoothstep(.70,.92,highOpt.a)*.70);\n'
# Class-only separately diagnostic; use only if baseline reveals discrepancy.
sc=s.replace(setup,setup+cl)
marker='  // Real source tint is independent of the authored smaller-than-source'
detail='''  // Cross-date class-separated and cross-band corroborated native
  // optical highpass. Limited multiplicative prior, not calibrated
  // reflectance. Source illumination may remain. No direct-light change.
  float highDetail=(highOpt.r*1.55-.90)*highOpt.g*highOptScope;
  albedo*=exp(clamp(highDetail*.90,-.45,.32));
'''
assert marker in s
(p/'cp053-contrast-template.html').write_text(s.replace(marker,detail+marker))
(p/'cp053-combined-template.html').write_text(sc.replace(marker,detail+marker))
for n,t in [('base',s),('candidate',sc)]:
 t=t.replace('color=vec4(clamp(tint,0.,1.),1.);','color=vec4(0.,0.,0.,1.);').replace('color=vec4(clamp(rgb,0.,1.),1.);','color=vec4(vec3(clamp(snow,0.,1.)),1.);')
 (p/f'cp053-mask-{n}-template.html').write_text(t)
