#!/usr/bin/env python3
"""Source/class mask diagnostic on exact existing native terrain. No material
or geometry changes; prepare only, not actual render."""
from pathlib import Path
import re,json
p=Path(__file__).parent;a=json.load(open(p/'data/cp070-source-class-atlas.json'));assert a['gate']
s=(p/'cp044-historic-debris-template.html').read_text()
sky='\nin vec2 q;out vec4 color;void main(){color=vec4(0.,0.,0.,1.);}\n'
terrain=f'''
in vec3 p;in float d,kind,cp041ViewDepth;out vec4 color;
uniform sampler2D CP070Class;
void main(){{
 vec2 uv=(p.xz-vec2({a["world_origin_model_m"][0]:.8f},{a["world_origin_model_m"][1]:.8f}))/vec2({a["width"]*4:.8f},{a["height"]*4:.8f});
 float footprint=max(length(dFdx(p)),length(dFdy(p)));
 vec3 cls=vec3(0.);
 if(kind<.1&&all(greaterThanEqual(uv,vec2(0.)))&&all(lessThan(uv,vec2(1.))))cls=texture(CP070Class,uv).rgb;
 float bare=step(.5,cls.r),snow=step(.5,cls.g),native=step(.5,cls.b);
 // Red/green source class only. Blue direct source-supported close bare
 // with <=12cm modeled pixel footprint and <100m distance for scan detail.
 float eligible=bare*step(footprint,.12)*step(d,100.)*native;
 gl_FragDepth=log2(1.+max(.0,cp041ViewDepth))/log2(260001.);
 color=vec4(bare*native,snow*native,eligible,1.);
}}
'''
for name,fs in [('sky',sky),('terrain',terrain)]:
 pat=r'(const '+name+r'=prog\(header\+`.*?`,header\+`)(.*?)(`\);)'
 s,n=re.subn(pat,lambda m:m[1]+fs+m[3],s,flags=re.S);assert n==1
(p/'cp070-source-mask-template.html').write_text(s)
