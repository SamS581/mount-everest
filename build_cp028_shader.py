#!/usr/bin/env python3
from pathlib import Path
import json
p=Path(__file__).parent;d=json.loads((p/'data/cp028-vista-report.json').read_text());x,z,x1,z1=d['ground_bounds']
s=(p/'cp022-day-template.html').read_text()
s=s.replace('vec3 N=normalize(nrm);float alt=p.y+5000.;',f'vec3 N=normalize(nrm);float alt=p.y+5000.;vec2 vistaUV=(p.xz-vec2({x:.7f},{z:.7f}))/vec2({x1-x:.7f},{z1-z:.7f});float vistaLocal=VistaMode*smoothstep(0.,.055,min(min(vistaUV.x,1.-vistaUV.x),min(vistaUV.y,1.-vistaUV.y)));')
s=s.replace('if(GlacierMode>.5&&kind<.995){','if((GlacierMode>.5||vistaLocal>.001)&&kind<.995){')
s=s.replace('float closeBody=(1.-smoothstep(18.,100.,length(p.xz-Patch3)));','float closeBody=max(1.-smoothstep(18.,100.,length(p.xz-Patch3)),vistaLocal);')
# Generic real grit color normal and roughness remain physically mapped at
# source scan physical width; no photographic plane.
s=s.replace('if(GlacierMode>.5&&kind>.995&&kind<1.15&&length(p.xz-Patch3)<80.){','if((GlacierMode>.5&&length(p.xz-Patch3)<80.||vistaLocal>.001)&&kind>.995&&kind<1.15){')
s=s.replace('(uv.y+float(panel))/4.','(uv.y+float(panel))/5.')
s=s.replace('float skyVisibility=sky/max','if(kind<.995&&vistaLocal>.001){vec2 vs=texture(ContactTex,vec2(vistaUV.x,(vistaUV.y+4.)/5.)).rg;direct*=vs.x;sky*=vs.y;}float skyVisibility=sky/max')
(p/'cp028-vista-template.html').write_text(s)
