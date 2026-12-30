#!/usr/bin/env python3
"""Frozen historical class-only material and actual class mask; exact terrain, dates separate."""
from pathlib import Path
import json
p=Path(__file__).parent
s=(p/'cp044-historic-debris-template.html').read_text()
x,z,X,Z=json.loads((p/'data/cp057-ice-vista-report.json').read_text())['atlas_world_bounds_xz']
a='uniform sampler2D CP038Mask,HdrSky;';assert s.count(a)==1
s=s.replace(a,a+'uniform sampler2D CP057Ice;')
marker='  float visibleShade=shade;';assert s.count(marker)==1
code=f'''  vec2 uv57=(p.xz-vec2({x:.1f},{z:.1f}))/vec2({X-x:.1f},{Z-z:.1f});
  float class57=0.;
  if (all(greaterThanEqual(uv57,vec2(0.))) && all(lessThanEqual(uv57,vec2(1.)))) class57=texture(CP057Ice,uv57).r*(1.-clamp(kind,0.,1.));
  // 2016 remotely classified exposed ice (2017 terrain independently supported).
  // This muted generic dirty-ice analog is not measured local reflectance or precise ice morphology.
  float w57=smoothstep(.10,.85,class57)*.82;
  vec3 material57=mix(vec3(.18,.225,.24),vec3(.39,.46,.49),clamp(.25+.45*rough+.30*clamp(N.y,0.,1.),0.,1.));
  albedo=mix(albedo,material57,w57);
'''
s=s.replace(marker,code+marker)
(p/'cp057-ice-template.html').write_text(s)
mask=s.replace('color=vec4(clamp(tint,0.,1.),1.);','color=vec4(0.,0.,0.,1.);').replace('color=vec4(clamp(rgb,0.,1.),1.);','color=vec4(vec3(class57),1.);')
(p/'cp057-mask-template.html').write_text(mask)
