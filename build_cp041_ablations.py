#!/usr/bin/env python3
"""Additional native controls: original far haze and actual far geometry mask."""
from pathlib import Path
p=Path(__file__).parent;s=(p/'cp041-curved-template.html').read_text()
a=s.index('  if(cp041Far>.001){\n    float a=');b=s.index('  gl_FragDepth=',a)
(p/'cp041-curved-legacy-template.html').write_text(s[:a]+s[b:])
# binary diagnostic only, exact foreground occlusion and log depth. No
# scene appearance claim for this intentionally false-color visibility image.
s=s.replace('void main(){vec3 ray=normalize(F+R*q.x*A*T+U*q.y*T);','void main(){color=vec4(0.,0.,0.,1.);return;vec3 ray=normalize(F+R*q.x*A*T+U*q.y*T);')
s=s.replace('  color=vec4(clamp(rgb,0.,1.),1.);','  color=vec4(vec3(step(17210.9164,cp041Ring)),1.);')
(p/'cp041-curved-mask-template.html').write_text(s)
