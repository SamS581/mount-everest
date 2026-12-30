#!/usr/bin/env python3
"""Physically defined spherical horizon lookup correction for optional
high-model generic HDR environment; no current weather/actual terrain."""
from pathlib import Path
import json,numpy as np
p=Path(__file__).parent;d=p/'data';s=(p/'cp044-historic-debris-template.html').read_text()
# Same radius as prior CP041 curvature. The angular remap is an approximation
# of a generic sky photographed at local horizon, not an atmospheric simulation.
a='uniform vec3 F,R,U,S;uniform float A,T,VistaMode;uniform sampler2D HdrSky;';assert s.count(a)==1
s=s.replace(a,'uniform vec3 F,R,U,S,E;uniform float A,T,VistaMode;uniform sampler2D HdrSky;')
a='float elevation=asin(clamp(ray.y,0.,1.));';assert s.count(a)==2
b="""float elevationRaw=asin(clamp(ray.y,-1.,1.));
 float h50=max(0.,E.y+5000.);
 // Scope: optional high-model sky only; lower prior sky remains exact.
 float h50Gate=smoothstep(7000.,8500.,h50);
 float dip50=acos(6371000./(6371000.+h50))*h50Gate;
 float elevation=h50Gate<=0.?asin(clamp(ray.y,0.,1.)):clamp((elevationRaw+dip50)*(.5*3.14159265)/(.5*3.14159265+dip50),0.,.5*3.14159265);
 // Sky below ideal horizon remains unknown in this finite model.
 // No fabricated Earth/terrain fill; negative beyond dip clamps to source horizon."""
s=s.replace(a,b)
(p/'cp050-horizon-template.html').write_text(s)
# Actual sky visibility mask from original same-geometry shader, same depth.
m=(p/'cp044-historic-debris-template.html').read_text().replace('color=vec4(clamp(tint,0.,1.),1.);','color=vec4(1.,1.,1.,1.);')
a='  color=vec4(clamp(rgb,0.,1.),1.);';assert m.count(a)==1;m=m.replace(a,'  color=vec4(0.,0.,0.,1.);');(p/'cp050-sky-mask-template.html').write_text(m)
Q=json.load(open(d/'cp040-peak-native-views.json'))['highest_views']
r={'scope':'Generic CC0 source sky direction remap for high-model optional panorama. Physical geometric ideal sea-level horizon approximation only; generic sky/lighting not historical Everest weather. Below ideal horizon unknown terrain not synthesized. No geometric source or actual access/conditions change.','radius_m':6371000,'high_scope_altitude_m':[7000,8500],'ideal_horizon_formula':'acos(R/(R+h)); angular remap shifts generic horizon to -dip, zenith fixed; low model gate zero, far haze uses same source direction','peak_model_eye_altitudes_m':[float(v['eye']+5000) for v in Q],'peak_model_ideal_horizon_depression_deg':[float(np.rad2deg(np.arccos(6371000/(6371000+v['eye']+5000)))) for v in Q],'source_sky':'Poly Haven Kloofendal 48d Partly Cloudy Pure Sky CC0, previously verified CP022, generic atmosphere','geometry_and_solar_irradiance_unchanged':True,'below_ideal_horizon_no_new_terrain':True}
(d/'cp050-horizon-design.json').write_text(json.dumps(r,indent=2)+'\n');print(r)
