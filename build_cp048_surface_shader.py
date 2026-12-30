#!/usr/bin/env python3
"""World-fixed corroborated dated optical class/contrast appearance.
Preserve CP047 exact geometry and CP044 historical debris. No projection."""
from pathlib import Path
import json,base64,hashlib,numpy as np
from PIL import Image
p=Path(__file__).parent;d=p/'data';s=(p/'cp044-historic-debris-template.html').read_text()
f=d/'cp048-corroborated-surface-mask.png'
if (d/'cp048-corroborated-surface-mask.json').exists():
 q=json.load(open(d/'cp048-corroborated-surface-mask.json'));raw=base64.b64decode(q['b64']);assert hashlib.sha256(raw).hexdigest()==q['sha256'];A=np.frombuffer(raw,np.uint8).reshape(q['height'],q['width'],3);Image.fromarray(A).save(f);assert np.array_equal(np.array(Image.open(f)),A)
else:
 A=np.array(Image.open(f).convert('RGB'));raw=A.tobytes();meta=json.load(open(d/'cp017-native-acquisition.json'));audit=json.load(open(d/'cp048-source-audit.json'));assert hashlib.sha256(raw).hexdigest()==audit['packed_sha256'];q={'height':A.shape[0],'width':A.shape[1],'geotransform':meta['dates']['2024-10-28']['bands']['scl']['geotransform']}
g=q['geotransform'];B=json.load(open(d/'satellite-acquisition.json'))['grid']['bounds'];L=json.load(open(d/'lod-report.json'));st=L['step_m'];o=L['origin_px'];m=(B[2]-B[0])/1024;x=(g[0]-B[0])/m*st-(o+.5)*st;z=(B[3]-g[3])/m*st-(o+.5)*st;w=g[1]*q['width']/m*st;h=-g[5]*q['height']/m*st
Q=json.load(open(d/'cp045-harmonic-eye-report.json'))['views'][0]
mark='uniform sampler2D CP038Mask,HdrSky;';assert s.count(mark)==1
s=s.replace(mark,mark+'uniform sampler2D CP048Surface;')
mark='  float fine=fbm(p*.7);';assert s.count(mark)==1
s=s.replace(mark,f'''
  // Separate temporally mixed dated scenic interpretation: two-date class
  // corroboration, 2024, not measured 2002–16 rock/snow or actual current state.
  vec2 uv48=(p.xz-vec2({x:.9f},{z:.9f}))/vec2({w:.9f},{h:.9f});
  vec2 surf48=texture(CP048Surface,clamp(uv48,0.,1.)).rg;
  float edge48=smoothstep(0.,.025,min(min(uv48.x,1.-uv48.x),min(uv48.y,1.-uv48.y)));
  float region48=(1.-smoothstep(4500.,5500.,length(p.xz-vec2({Q['x']:.8f},{Q['z']:.8f}))));
  float cp048Weight=edge48*region48*smoothstep(200.,380.,d)*(1.-smoothstep(4200.,5000.,d))*smoothstep(.6,.95,surf48.g)*(1.-smoothstep(.05,.25,gc.g))*(1.-smoothstep(.01,.10,kind));
  snow=mix(snow,smoothstep(.18,.82,surf48.r),cp048Weight*.88);
'''+mark)
# Existing independent native contrast atlas: retain physical material shading,
# apply corroborated broad 45m-scale optical contrast only where class support
# and earlier source mask agree, no direct source projected photograph.
mark='  // Real source tint is independent of the authored smaller-than-source';assert s.count(mark)==1
s=s.replace(mark,'''
  if(cp048Weight>.001){
    vec2 duv48=vec2(westUV.x*(800./1024.),(512.+westUV.y*800.)/1536.);
    vec2 native48=texture(WestShadow,duv48).rg;
    float logcontrast48=native48.r*1.55-.90;
    albedo*=exp(clamp(logcontrast48*cp048Weight*native48.g*.95,-.65,.40));
  }
'''+mark)
(p/'cp048-optical-template.html').write_text(s)
# Actual diagnostic snow fraction (linear quantized grayscale) on both shaders.
for tag,t in [('base',(p/'cp044-historic-debris-template.html').read_text()),('candidate',s)]:
 t=t.replace('color=vec4(clamp(tint,0.,1.),1.);','color=vec4(0.,0.,0.,1.);')
 a='  color=vec4(clamp(rgb,0.,1.),1.);';assert t.count(a)==1;t=t.replace(a,'  color=kind<.01?vec4(vec3(clamp(snow,0.,1.)),1.):vec4(0.,0.,0.,1.);')
 (p/f'cp048-snow-{tag}-template.html').write_text(t)
q={'scope':'Separate 2024 dated appearance scenario over 2002–16 geometry. Not intrinsic albedo, measured snow fraction/current conditions; earlier mapped historical debris preserved. No photo projection or geometry changes.','map_raw_sha256':hashlib.sha256(raw).hexdigest(),'map_png_sha256':hashlib.sha256(f.read_bytes()).hexdigest(),'shape':[q['height'],q['width']], 'world_bounds_m':[x,z,x+w,z+h], 'source_class_blend_max':.88,'contrast_scale':.95,'geometry_exact':'CP047','source_class_support':'two training-date SCL agreement only; prior source 20m resampled to existing 800 grid; held date not involved in selection'}
(d/'cp048-material-design.json').write_text(json.dumps(q,indent=2)+'\n');print(q)
