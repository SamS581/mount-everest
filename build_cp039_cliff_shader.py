#!/usr/bin/env python3
"""Separate physically scaled broader bare-cliff material surface.
Never interprets generic marble scan as surveyed geology or current snow."""
from pathlib import Path
import json
p=Path(__file__).parent
A=json.load(open(p/'data/cp039-cliff-mask.json'));tex=json.load(open(p/'data/cp039-cliff05-material.json'))
Q=json.load(open(p/'data/cp038-region-report.json'))['views'][0]
s=(p/'cp038-transition-template.html').read_text();mark='uniform sampler2D CP038Mask;'
assert s.count(mark)==1;s=s.replace(mark,mark+'uniform sampler2D CP039Mask,CP039CliffTex;')
mark='void main(){\n  vec3 N=normalize(nrm);'
assert s.count(mark)==1
s=s.replace(mark,'''float cp039Scan(vec2 uv){
 float a=texture(CP039CliffTex,uv).r;
 mat2 rot=mat2(.8,-.6,.6,.8);
 float b=texture(CP039CliffTex,rot*uv+vec2(.37,.23)).r;
 return mix(a,b,gritBlend(vec2(uv.x*.43+4.,uv.y*.43-6.)));
}
'''+mark)
x0,z0,x1,z1=A['world_bounds']
mark='  float fine=fbm(p*.7);';assert s.count(mark)==1
s=s.replace(mark,f'''
  // March2017 native slope, corroborated 2024 source-date bare classes,
  // no source-supported local lithology or subpixel appearance claim.
  vec2 cp039UV=(p.xz-vec2({x0:.9f},{z0:.9f}))/vec2({x1-x0:.9f},{z1-z0:.9f});
  vec3 cp039Data=texture(CP039Mask,clamp(cp039UV,0.,1.)).rgb;
  float cp039Weight=cp039Data.r*(1.-smoothstep(.01,.1,kind))*step(0.,cp039UV.x)*step(cp039UV.x,1.)*step(0.,cp039UV.y)*step(cp039UV.y,1.);
  snow=mix(snow,0.,cp039Weight*.96);
'''+mark)
s=s.replace('cp038Weight*.72);','cp038Weight*.72*(1.-cp039Weight));')
mark='  // Material detail is physically motivated but not measured at this site.'
s=s.replace(mark,f'''
  if(cp039Weight>.001){{
    float nx=cp039Data.g*2.-1.,nz=cp039Data.b*2.-1.,ny=sqrt(max(.04,1.-nx*nx-nz*nz));
    vec3 w=pow(abs(vec3(nx,ny,nz)),vec3(5.));w/=max(.0001,dot(w,vec3(1.)));
    vec3 pos=p-vec3({Q['x']:.9f},260.,{Q['z']:.9f});
    // Same world-fixed actual 20m scan phase used for material and geometric surface.
    float sourceL=(w.x*cp039Scan(pos.zy/20.)+w.y*cp039Scan(pos.xz/20.)+w.z*cp039Scan(pos.xy/20.))/max(.01,{tex['median_luminance']:.9f});
    stone*=mix(1.,clamp(sourceL,.42,1.65),cp039Weight*.85);
  }}
'''+mark)
(p/'cp039-cliff-template.html').write_text(s)
