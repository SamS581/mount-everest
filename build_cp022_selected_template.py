#!/usr/bin/env python3
from pathlib import Path
p=Path(__file__).parent;s=(p/'build_cp022_template.py').read_text().replace('cp022-sky-hdr.json','cp022-sky-selected.json').replace('cp022-hdr-template.html','cp022-selected-template.html')
exec(compile(s,'<CP022 selected template>', 'exec'),{'__file__':str(p/'build_cp022_template.py')})
pnew=p/'cp022-selected-template.html';s=pnew.read_text();original=(p/'index-template.html').read_text()
# Preserve selected western view precisely, not the washed clear HDR trial.
i=s.index('float az=atan(ray.x,-ray.z)/(2.*3.14159265)+.5;');start=original.index('float k=pow(max(0.,ray.y),.53);');end=original.index('}',original.index('color=vec4(clamp(tint,0.,1.),1.);',start))
s=s[:i]+'if(VistaMode>.5){'+original[start:end]+'return;}\n'+s[i:]
a='vec3 energy=albedo*(hdrIrradiance(N)*skyVisibility+solar*direct);'
start=original.index('vec3 energy=albedo*(');end=original.index(';',start)+1
s=s.replace(a,a+'\n  if(VistaMode>.5)'+original[start:end].replace('vec3 energy=','energy='))
a='rgb=mix(rgb,hdrHorizon(ray),air*mix(.76,.63,VistaMode));'
start=original.index('rgb=mix(rgb,mix(vec3(.53,.68,.86)');end=original.index(';',start)+1
s=s.replace(a,'if(VistaMode>.5)'+original[start:end]+'else '+a)
assert 'if(VistaMode>.5)energy=' in s and 'if(VistaMode>.5)rgb=' in s
pnew.write_text(s)
