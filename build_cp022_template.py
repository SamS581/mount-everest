#!/usr/bin/env python3
"""Construct alternate scene template using actual generic pure sky radiance.
Keep original CP019 and CP021 shader/runtime untouched for reproducibility."""
from pathlib import Path
import json,base64
import numpy as np
root=Path(__file__).parent
s=(root/'index-template.html').read_text();m=json.loads((root/'data/cp022-sky-hdr.json').read_text())
atlas=np.frombuffer(base64.b64decode(m['b64']),np.uint8).reshape(m['height'],m['width'],3)
def gl(v):return "vec3("+",".join(f"{float(x):.8f}" for x in v)+")"
def coeff(k):return m[k]['sh_coefficients']
sky='''in vec2 q;out vec4 color;
uniform vec3 F,R,U,S;uniform float A,T,VistaMode;uniform sampler2D HdrSky;
void main(){vec3 ray=normalize(F+R*q.x*A*T+U*q.y*T);
float az=atan(ray.x,-ray.z)/(2.*3.14159265)+.5;
float elevation=asin(clamp(ray.y,0.,1.));
float v=clamp((1.-elevation/(.5*3.14159265))*.5,.00098,.49902)+VistaMode*.5;
vec3 tint=texture(HdrSky,vec2(az,v)).rgb;
color=vec4(clamp(tint,0.,1.),1.);}'''
start=s.index('in vec2 q;out vec4 color;');end=s.index(chr(96)+');',start);s=s[:start]+sky+s[end:]
basis=['1.','N.x','N.y','N.z','N.x*N.y','N.y*N.z','N.z*N.x','N.x*N.x-N.z*N.z','3.*N.y*N.y-1.']
terms=[]
for i,b in enumerate(basis):terms.append('mix('+gl(coeff('normal')[i])+','+gl(coeff('vista')[i])+',VistaMode)*('+b+')')
func='vec3 hdrIrradiance(vec3 N){return max(vec3(0.),'+ '+'.join(terms)+');}\n'
# Sky horizon radiance is azimuthal source-derived color, projected to
# the same display response as the visible atlas. No extra terrain sampler.
for i,k in enumerate(['normal','vista']):
 rows=atlas[256*i+244:256*i+256].reshape(12,8,128,3)
 rgb=np.median(rows,axis=(0,2))/255.
 func+=f'vec3 hdrHorizon{i}(float az){{vec3 v[8]=vec3[8]('+','.join(gl(v) for v in rgb)+');float u=fract(az)*8.-.5;float a=floor(u);return mix(v[int(mod(a,8.))],v[int(mod(a+1.,8.))],fract(u));}\n'
func+='vec3 hdrHorizon(vec3 ray){float az=atan(ray.x,-ray.z)/(2.*3.14159265)+.5;return mix(hdrHorizon0(az),hdrHorizon1(az),VistaMode);}\n'
t=s.index('void main(){\n  vec3 N=');s=s[:t]+func+s[t:]
old='vec3 energy=albedo*(mix(vec3(.52,.73,1.),vec3(.44,.65,.93),VistaMode)*sky+mix(vec3(1.2,1.10,.96),vec3(1.40,1.26,1.09),VistaMode)*direct);'
new='float skyVisibility=sky/max(.05,mix(.16,.10,VistaMode)+.19*clamp(N.y,0.,1.));\n  vec3 solar=mix('+gl(m['normal']['solar_rgb'])+','+gl(m['vista']['solar_rgb'])+',VistaMode);\n  vec3 energy=albedo*(hdrIrradiance(N)*skyVisibility+solar*direct);'
assert old in s;s=s.replace(old,new)
old='mix(vec3(.53,.68,.86),vec3(.39,.53,.73),VistaMode)+vec3(.13,.08,.025)*mie'
assert old in s;s=s.replace(old,'hdrHorizon(ray)')
old="uploadTexture(materials.glacierContext,15,G.CLAMP_TO_EDGE);"
assert old in s;s=s.replace(old,old+"uploadTexture(materials.hdrSky,16,G.REPEAT);G.texParameteri(G.TEXTURE_2D,G.TEXTURE_MIN_FILTER,G.LINEAR);G.texParameteri(G.TEXTURE_2D,G.TEXTURE_WRAP_T,G.CLAMP_TO_EDGE);")
s=s.replace("su=uniforms(sky,['F','R','U','S','A','T','VistaMode'])","su=uniforms(sky,['F','R','U','S','A','T','VistaMode','HdrSky'])").replace('G.uniform1f(su.VistaMode,viewIndex===3?1:0);','G.uniform1i(su.HdrSky,16);G.uniform1f(su.VistaMode,viewIndex===3?1:0);')
(root/'cp022-hdr-template.html').write_text(s)
