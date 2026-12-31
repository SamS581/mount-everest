#!/usr/bin/env python3
"""Frozen generic snow material trial with exact previous skin geometry."""
from pathlib import Path
import hashlib,json,re
import numpy as np
from scipy.ndimage import gaussian_filter
from PIL import Image
p=Path('.');d=p/'data';a=json.load(open(d/'cp076-material-atlas.json'));assert a['gate'] and a['scope_fraction']==1.
rep=json.load(open(d/'cp037-snow-scan-report.json'));raw=(d/'cp037-snow02-256-height.u16').read_bytes();assert hashlib.sha256(raw).hexdigest()==rep['derived_sha256']
h=np.frombuffer(raw,'<u2').reshape(256,256).astype(np.float32)/65535
lo,hi=np.percentile(h,[1,99]);h=np.clip((h-lo)/(hi-lo),0,1);wide=gaussian_filter(h,20,mode='wrap')
# Same original broad UV blend, 16-bit exact normalized range. Packed 2 bytes
# sampled linearly per channel; error bounded <1/65535 at texel centers.
wide16=np.rint(wide*65535).astype(np.uint16);P=np.zeros((256,256,3),np.uint8);P[:,:,0]=wide16>>8;P[:,:,1]=wide16&255
Image.fromarray(P).save(d/'cp076-uv-blend-wide.png')
s=(p/'cp022-day-template.html').read_text();assert s.count('uniform sampler2D HdrSky;')>=1
origin=a['world_origin_m'];centre=a['centre_model_m'];size=a['width']*a['cell_m'];mean=a['source_mean_linear_RGB'];ao=a['source_ao_mean']
support=f'''
float cp076Weight(vec3 X,float kind){{
 vec2 uv=(X.xz-vec2({origin[0]:.8f},{origin[1]:.8f}))/{size:.8f};
 if(kind>=.1||any(lessThan(uv,vec2(0.)))||any(greaterThanEqual(uv,vec2(1.))))return 0.;
 float mask=texture(CP076Mask,uv).r;
 return mask*(1.-smoothstep(54.,83.,length(X.xz-vec2({centre[0]:.10f},{centre[1]:.10f}))));
}}
'''
# Explicit sky/background black, exact original terrain vertex, same depth.
maskfs='\nin vec3 p;in float d,kind;out vec4 color;uniform sampler2D CP076Mask;\n'+support+'''
void main(){color=vec4((cp076Weight(p,kind)>.001?1.:0.),0.,0.,1.);}
'''
skyfs='\nin vec2 q;out vec4 color;void main(){color=vec4(0.,0.,0.,1.);}\n'
ms=s
for name,fs in [('sky',skyfs),('terrain',maskfs)]:
 pat=r'(const '+name+r'=prog\(header\+\`.*?\`,header\+\`)(.*?)(\`\);)'
 ms,n=re.subn(pat,lambda m:m[1]+fs+m[3],ms,flags=re.S);assert n==1
(p/'cp076-source-mask-template.html').write_text(ms)
# Original normal day shader; add generic full maps and replace previous scan
# response only inside the independent class/terrain mask.
key='void main(){\n  vec3 N=normalize(nrm);'
assert s.count(key)==1
helper='uniform sampler2D CP076Mask,CP076Diffuse,CP076Normal,CP076ARM,CP076Wide;\n'+support+'''
mat2 cp076Rot(float th){return mat2(cos(th),sin(th),-sin(th),cos(th));}
vec2 cp076Grad(vec2 v){return v-.5;}
vec3 cp076Fresnel(float vh){float f0=pow((1.31-1.)/(1.31+1.),2.);return vec3(f0+(1.-f0)*pow(1.-vh,5.));}
'''
s=s.replace(key,helper+key)
key='  float detailWeight=max('
assert s.count(key)==1;s=s.replace(key,'  vec3 cp076Macro=albedo;\n'+key)
key='  float visibleShade=shade;';assert s.count(key)==1
body=f'''
  float cp076W=cp076Weight(p,kind),cp076Rough=.80135778;
  if(cp076W<=.001)cp076W=0.;
  vec2 cp076dx=dFdx(p.xz),cp076dy=dFdy(p.xz);
  if(cp076W>.001){{
    // Same two world-fixed 2m UV fields and broad blend as actual CP037 skin,
    // not camera aligned. Preserve its measured coarse geometry and authored
    // geometric fine relief; use only residual normal detail from the scan.
    vec2 q=p.xz-vec2({centre[0]:.10f},{centre[1]:.10f});
    mat2 R0=cp076Rot(.2),R1=cp076Rot(1.093),RW=cp076Rot(.29);
    vec2 u0=R0*q/2.+vec2(.12,.82),u1=R1*q/2.+vec2(.76,.37);
    vec2 d0=R0*cp076dx/2.,e0=R0*cp076dy/2.,d1=R1*cp076dx/2.,e1=R1*cp076dy/2.;
    vec2 uw=RW*q/27.+vec2(.23,.15);
    vec2 v=textureGrad(CP076Wide,uw,RW*cp076dx/27.,RW*cp076dy/27.).rg;
    float blend=smoothstep(.25,.75,(v.r*65280.+v.g*255.)/65535.);
    vec3 rgb=mix(textureGrad(CP076Diffuse,u0,d0,e0).rgb,textureGrad(CP076Diffuse,u1,d1,e1).rgb,blend);
    // Genuine color relative to source linear mean, preserve prior macro
    // mean snow contribution instead of assuming the scan calibrated albedo.
    rgb/=vec3({mean[0]:.10f},{mean[1]:.10f},{mean[2]:.10f});
    albedo=mix(albedo,clamp(cp076Macro*rgb,0.,1.),cp076W);
    vec2 g0=cp076Grad(textureGrad(CP076Normal,u0,d0,e0).rg),g1=cp076Grad(textureGrad(CP076Normal,u1,d1,e1).rg);
    vec2 g=mix(transpose(R0)*g0,transpose(R1)*g1,blend);
    vec3 n0=normalize(nrm),grad=vec3(g.x,0.,g.y);
    grad-=n0*dot(grad,n0);
    float fp=1.-smoothstep(.018,.065,footprint);
    N=normalize(mix(N,normalize(n0+grad*fp),cp076W));
    vec3 ar=mix(textureGrad(CP076ARM,u0,d0,e0).rgb,textureGrad(CP076ARM,u1,d1,e1).rgb,blend);
    // Fine relative occlusion only, no duplicate coarse terrain/sky shadows.
    gritAO*=mix(1.,min(1.,ar.r/{ao:.10f}),cp076W*fp);
    cp076Rough=ar.g;
  }}
'''
s=s.replace(key,body+key)
key='  energy+=snowSpec*vec3(1.,.94,.83)+nearPatch*snow*iceFresnel*vec3(.25,.38,.55);'
assert s.count(key)==1
spec='''  energy+=(1.-cp076W)*(snowSpec*vec3(1.,.94,.83)+nearPatch*snow*iceFresnel*vec3(.25,.38,.55));
  if(cp076W>.001){
    // Generic opaque snow diffuse + rough dielectric GGX; ice IOR 1.31,
    // measured scan roughness is artist map not measured Everest material.
    // No translucency/emission fake or added irradiance.
    float nl=max(dot(N,S),0.),nv=max(dot(N,V),0.001),nh=max(dot(N,H),0.),vh=max(dot(V,H),0.);
    float rr=max(.05,cp076Rough),a2=pow(rr,4.),den=nh*nh*(a2-1.)+1.;
    float D=a2/(3.14159265*den*den);
    float k=pow(rr+1.,2.)/8.;
    float G=(nl/(nl*(1.-k)+k))*(nv/(nv*(1.-k)+k));
    vec3 f=cp076Fresnel(vh)*D*G/max(4.*nl*nv,.001);
    energy+=cp076W*solar*direct*f;
  }'''
s=s.replace(key,spec)
(p/'cp076-snow-material-template.html').write_text(s)
print('candidate',hashlib.sha256((p/'cp076-snow-material-template.html').read_bytes()).hexdigest(),'mask',hashlib.sha256((p/'cp076-source-mask-template.html').read_bytes()).hexdigest())
