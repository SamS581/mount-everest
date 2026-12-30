#!/usr/bin/env python3
"""Four quarter-pixel projection samples, exact CP041 materials,
geometry, original derivative behavior and atmosphere. Native QA only.
"""
from pathlib import Path
import json
p=Path(__file__).parent;s=(p/'cp041-curved-template.html').read_text()
samples=[]
# Quarter-pixel lattice aligns with 2× reference sample centers at
# each original pixel. Shader projection offset is in NDC, sky ray
# uses inverse offset. No camera movement or world geometry changes.
for i,(dx,dy) in enumerate([(-.25,-.25),(.25,-.25),(-.25,.25),(.25,.25)]):
 jx=2*dx/800;jy=2*dy/450
 a='void main(){vec3 ray=normalize(F+R*q.x*A*T+U*q.y*T);'
 b=f'void main(){{vec3 ray=normalize(F+R*(q.x-({jx:.12f}))*A*T+U*(q.y-({jy:.12f}))*T);'
 assert s.count(a)==1
 t=s.replace(a,b)
 a='gl_Position=vec4(dot(k,R)/(A*T),dot(k,U)/T,((far+near)/(far-near))*z-2.*far*near/(far-near),z);}'
 b=f'gl_Position=vec4(dot(k,R)/(A*T),dot(k,U)/T,((far+near)/(far-near))*z-2.*far*near/(far-near),z);gl_Position.xy+=vec2({jx:.12f},{jy:.12f})*gl_Position.w;}}'
 assert t.count(a)==1;t=t.replace(a,b)
 (p/f'cp042-jitter-{i}-template.html').write_text(t)
 samples.append({'sample':i,'pixel_offsets':[dx,dy],'ndc_projection_offsets':[jx,jy]})
(p/'data/cp042-jitter-design.json').write_text(json.dumps({'scope':'Four actual quarter-pixel projection samples at 800×450; exact CP041 materials, geometry, light, air, original derivative behavior. Linear-light averaging after tone mapped framebuffer; not physical radiance before tonemapping, not browser runtime or performance.','samples':samples},indent=2)+'\n')
