#!/usr/bin/env python3
"""Dated historical debris material interpretation on CP043 exact terrain.
Source GFZ 2013–17 class, separate RGI 1999/2024 snow observations;
no fine surveyed rock type, current terrain, or real access claim."""
from pathlib import Path
import numpy as np,hashlib,json,base64
p=Path(__file__).parent;d=p/'data';s=(p/'cp041-curved-template.html').read_text()
Q=json.load(open(d/'cp043-glacier-views.json'))['views'][0];A=json.load(open(d/'glacier-context-material.json'));R=json.load(open(d/'grit-material.json'))['color']
assert hashlib.sha256(base64.b64decode(A['b64'])).hexdigest()==A['sha256']
raw=base64.b64decode(R['b64']);assert hashlib.sha256(raw).hexdigest()==R['sha256']
avg=np.mean((np.frombuffer(raw,np.uint8).reshape(-1,3)/255.)**2.2,axis=0)
# World-fixed broad support, suppress only beyond scope and existing
# source atlas. Terrain/source masks unchanged; no displacement.
marker='  float fine=fbm(p*.7);';assert s.count(marker)==1
s=s.replace(marker,f'''
  // CP044 optional source-defined older debris extent. Snow in this
  // illustrative partly exposed condition is not a measured snow fraction.
  vec2 cp044Centre=vec2({Q['x']:.8f},{Q['z']:.8f});
  float cp044Radius=length(p.xz-cp044Centre);
  float cp044Edge=smoothstep(0.,.025,min(min(westUV.x,1.-westUV.x),min(westUV.y,1.-westUV.y)));
  float cp044Debris=gc.g*cp044Edge*(1.-smoothstep(2000.,2600.,cp044Radius))*(1.-smoothstep(.01,.10,kind));
  float cp044Snow=0.06+0.22*(1.-gc.b); // inferred exposure, not historic snow measurement
  snow=mix(snow,cp044Snow,cp044Debris*.95);
'''+marker)
marker='  vec3 albedo=mix(stone,ice,snow);';assert s.count(marker)==1
s=s.replace(marker,f'''
  if(cp044Debris>.001){{
    // Real generic scan mean in linear RGB, broad 8.1m analog not local rock type.
    vec3 W44=pow(abs(N),vec3(4.));W44/=max(dot(W44,vec3(1.)),.001);
    vec3 X44=nonPeriodicCliff(p.zy/8.1),Y44=nonPeriodicCliff(p.xz/8.1),Z44=nonPeriodicCliff(p.xy/8.1);
    float L44=(X44.r*W44.x+Y44.r*W44.y+Z44.r*W44.z)/max(.01,CliffMedian);
    vec3 genericGrit=vec3({avg[0]:.8f},{avg[1]:.8f},{avg[2]:.8f})*clamp(L44,.62,1.48);
    stone=mix(stone,genericGrit,cp044Debris*.92);
  }}
'''+marker)
# Remove reflected source spectral tint on historically exposed new
# debris only; broad measured texture is already represented in source class.
marker='  albedo*=mix(vec3(1.),relativeTint,cp041Source';assert s.count(marker)==1
s=s.replace(marker,'  relativeTint=mix(relativeTint,vec3(1.),cp044Debris*.90);\n'+marker)
marker='if((GlacierMode>.5||cp038Weight>.001)&&kind<.995){';assert s.count(marker)==1
s=s.replace(marker,'if((GlacierMode>.5||cp038Weight>.001||cp044Debris>.001)&&kind<.995){')
marker='float closeBody=max(GlacierMode*(1.-smoothstep(18.,100.,length(p.xz-Patch3))),cp038Weight);';assert s.count(marker)==1
s=s.replace(marker,'float closeBody=max(max(GlacierMode*(1.-smoothstep(18.,100.,length(p.xz-Patch3))),cp038Weight),cp044Debris);')
# Direct source grit PBR near. At broader distance retain true-scale
# 8.1m texture modulation with actual generic tangent normals, no new noise.
marker='  // Mixed glacier/snow surface at intermediate visual scales, constrained'; assert s.count(marker)==1
s=s.replace(marker,'''
  if(cp044Debris>.001&&kind<.98){
    vec3 W44=pow(abs(N),vec3(4.));W44/=max(dot(W44,vec3(1.)),.001);
    vec3 X44=nonPeriodicCliff(p.zy/8.1),Y44=nonPeriodicCliff(p.xz/8.1),Z44=nonPeriodicCliff(p.xy/8.1);
    vec2 dx44=X44.gb*2.-1.,dy44=Y44.gb*2.-1.,dz44=Z44.gb*2.-1.;
    vec3 pt44=vec3(0.,dx44.y,dx44.x)*W44.x+vec3(dy44.x,0.,dy44.y)*W44.y+vec3(dz44.x,dz44.y,0.)*W44.z;
    float m44=cp044Debris*(1.-snow)*(1.-gritWeight)*(1.-smoothstep(2.8,11.,footprint));
    N=normalize(N+(pt44-N*dot(pt44,N))*m44*.67);
  }
'''+marker)
(p/'cp044-historic-debris-template.html').write_text(s)
# Actual depth-tested material support mask, all sky black, no geometry change.
m=s.replace('color=vec4(clamp(tint,0.,1.),1.);','color=vec4(0.,0.,0.,1.);')
a='  color=vec4(clamp(rgb,0.,1.),1.);';assert m.count(a)==1
m=m.replace(a,'  color=vec4(vec3(cp044Debris>.5?1.:0.),1.);')
(p/'cp044-debris-mask-template.html').write_text(m)
q={'scope':'Dated GFZ 2013–17 debris-class visual material candidate on separate 2002–16 model geometry, 1999 RGI historic context; 2024 SCL variable seasonal context, not observed snow fraction or current conditions. No real access/route/safety.', 'fixed_base_geometry':'CP043 all exact', 'material_source':'CC0 Rob Tuytel / Poly Haven generic 1.5m Rock Ground and CC0 Amal Kumar / Poly Haven generic 8.1m Marble Cliff06, not local geology', 'source_mask_sha256':A['sha256'],'generic_grit_color_hash':R['sha256'],'generic_grit_mean_linear':avg.tolist(),'world_fixed_support_radius_m':[2000,2600],'snow_fraction_model':[.06,.28],'no_displacement':True}
(d/'cp044-debris-design.json').write_text(json.dumps(q,indent=2)+'\n');print(q)
