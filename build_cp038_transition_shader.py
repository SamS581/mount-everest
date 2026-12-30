#!/usr/bin/env python3
"""One scoped material alternative. Global native/default template unchanged."""
from pathlib import Path
import json
p=Path(__file__).parent;A=json.load(open(p/'data/cp038-transition-mask.json'));Q=json.load(open(p/'data/cp038-region-report.json'))['views'][0]
s=(p/'cp022-day-template.html').read_text();x0,z0,x1,z1=A['bounds_world_m']
# Shader's coarse world atlas exactly same sample bounds as geometry.
mark='uniform vec2 MatMedian,Patch0,Patch1,Patch2,Patch3;'
assert s.count(mark)==1
s=s.replace(mark,'uniform sampler2D CP038Mask;'+mark)
mark='  float fine=fbm(p*.7);'
assert s.count(mark)==1
s=s.replace(mark,f'''
  // Optional mixed-date visual surface interpretation. Source SCL has
  // 20m native class resolution, not measured microgeometry or current snow.
  vec2 cp038Centre=vec2({Q['x']:.9f},{Q['z']:.9f});
  vec2 cp038UV=(p.xz-vec2({x0:.9f},{z0:.9f}))/vec2({x1-x0:.9f},{z1-z0:.9f});
  vec3 cp038Class=texture(CP038Mask,clamp(cp038UV,0.,1.)).rgb;
  float cp038Radius=length(p.xz-cp038Centre);
  float cp038Weight=(1.-smoothstep(70.,128.,cp038Radius))*smoothstep(.2,.8,cp038Class.g)*cp038Class.b*(1.-smoothstep(.01,.1,kind));
  float cp038Snow=smoothstep(.24,.76,cp038Class.r);
  snow=mix(snow,cp038Snow,cp038Weight*.98);
'''+mark)
# Apply genuine PBR generic grit to known exposed surface, not arbitrary
# noise or solid colored transition. Existing moraine branch remains exact.
mark='if(GlacierMode>.5&&kind<.995){'
assert s.count(mark)==1
s=s.replace(mark,'if((GlacierMode>.5||cp038Weight>.001)&&kind<.995){')
mark='float closeBody=(1.-smoothstep(18.,100.,length(p.xz-Patch3)));'
s=s.replace(mark,'float closeBody=max(GlacierMode*(1.-smoothstep(18.,100.,length(p.xz-Patch3))),cp038Weight);')
s=s.replace('vec2 uv1=p.xz/1.5;','vec2 gritPosition=cp038Weight>.001?p.xz-cp038Centre:p.xz;vec2 uv1=gritPosition/1.5;')
s=s.replace('float blend=gritBlend(vec2(p.x*.237+4.,p.z*.211-6.));','float blend=gritBlend(vec2(gritPosition.x*.237+4.,gritPosition.y*.211-6.));')
# At 10s of metres the generic source's mipmapped color can become flat.
# Preserve the genuine broad 8.1m source slope detail at true scale,
# as material appearance rather than geographic/lithologic survey.
mark='  // Material detail is physically motivated but not measured at this site.'
assert mark in s
s=s.replace(mark,'''  if(cp038Weight>.001){
   vec3 weights=pow(abs(N),vec3(4.));weights/=max(dot(weights,vec3(1.)),.001);
   vec3 X=nonPeriodicCliff(p.zy/8.1),Y=nonPeriodicCliff(p.xz/8.1),Z=nonPeriodicCliff(p.xy/8.1);
   float lit=(X.r*weights.x+Y.r*weights.y+Z.r*weights.z)/max(.01,CliffMedian);
   stone*=mix(1.,clamp(lit,.55,1.48),cp038Weight*.72);
  }
'''+mark)
(p/'cp038-transition-template.html').write_text(s)
