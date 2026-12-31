#!/usr/bin/env python3
"""One frozen generic source-class scoped material response. No geometry."""
from pathlib import Path
import json,hashlib
p=Path(__file__).parent
a=json.load(open(p/'data/cp070-source-class-atlas.json'));v=json.load(open(p/'data/cp070-actual-mask-validation.json'));assert v['passes_all']
s=(p/'cp044-historic-debris-template.html').read_text()
s=s.replace('uniform sampler2D CP038Mask,HdrSky;','uniform sampler2D CP038Mask,HdrSky,CP070Class;')
key='void main(){\n  vec3 N=normalize(nrm);'
assert s.count(key)==1
helper='''
 // Real generic scan, meter-scale world projection. Perturbation is the
 // surface-tangent gradient of planar normal slopes, blended by orientation.
 void cp070Sample(vec2 q,vec2 dx,vec2 dy,out vec3 c,out vec2 bump,out float ao,out float roughness){
   mat2 r=mat2(.80,-.60,.60,.80);
   vec2 uv=q/1.5,uv2=r*uv+vec2(.37,.23);
   dx/=1.5;dy/=1.5;
   float b=gritBlend(q*.237+vec2(4.,-6.));
   vec3 a=textureGrad(GritColor,uv,dx,dy).rgb,z=textureGrad(GritColor,uv2,r*dx,r*dy).rgb;
   c=mix(pow(a,vec3(2.2)),pow(z,vec3(2.2)),b);
   vec3 n1=textureGrad(GritNormal,uv,dx,dy).rgb,n2=textureGrad(GritNormal,uv2,r*dx,r*dy).rgb;
   vec2 g1=n1.rg*2.-1.,g2=n2.rg*2.-1.;
   g1/=sqrt(max(.09,1.-dot(g1,g1)));g2/=sqrt(max(.09,1.-dot(g2,g2)));
   bump=mix(g1,transpose(r)*g2,b);
   ao=mix(textureGrad(GritAux,uv,dx,dy).r,textureGrad(GritAux,uv2,r*dx,r*dy).r,b);
   roughness=mix(n1.b,n2.b,b);
 }
'''
s=s.replace(key,helper+key)
marker='  float visibleShade=shade;'
assert s.count(marker)==1
body=f'''
  // A separate dated visual interpretation: bare class must have native
  // 2017 geometry support and three-date 2024 optical confirmation.
  // No new measured lithology, displacements or actual snow/rock state.
  vec2 cp70=(p.xz-vec2({a["world_origin_model_m"][0]:.8f},{a["world_origin_model_m"][1]:.8f}))/vec2({a["width"]*4:.8f},{a["height"]*4:.8f});
  vec3 dpdx=dFdx(p),dpdy=dFdy(p);
  if(kind<.1&&footprint<.12&&d<100.&&all(greaterThanEqual(cp70,vec2(0.)))&&all(lessThan(cp70,vec2(1.)))){{
    ivec2 c=ivec2(floor(cp70*vec2(textureSize(CP070Class,0))));
    ivec2 sz=textureSize(CP070Class,0);
    if(all(greaterThan(c,ivec2(0)))&&all(lessThan(c,sz-ivec2(1)))){{
      vec3 cls=texelFetch(CP070Class,c,0).rgb;
      float support=cls.r*cls.b;
      // Bilinear interpolation of the 4m class mask is only a fade inside
      // confirmed bare support, not an assertion of subcell class precision.
      vec2 g=cp70*vec2(sz)-.5;ivec2 lo=ivec2(floor(g));vec2 f=fract(g);
      float fade=0.;
      for(int y=0;y<=1;y++)for(int x=0;x<=1;x++){{
        vec3 cl=texelFetch(CP070Class,lo+ivec2(x,y),0).rgb;
        fade+=cl.r*cl.b*(x==1?f.x:1.-f.x)*(y==1?f.y:1.-f.y);
      }}
      float w=support*fade*(1.-smoothstep(.07,.12,footprint))*(1.-smoothstep(80.,100.,d));
      if(w>.001){{
        vec3 N0=normalize(nrm);
        vec3 W=pow(abs(N0),vec3(4.));W/=max(dot(W,vec3(1.)),.0001);
        vec3 cx,cy,cz;vec2 gx,gy,gz;float ax,ay,az,rx,ry,rz;
        cp070Sample(p.yz,dpdx.yz,dpdy.yz,cx,gx,ax,rx);
        cp070Sample(p.xz,dpdx.xz,dpdy.xz,cy,gy,ay,ry);
        cp070Sample(p.xy,dpdx.xy,dpdy.xy,cz,gz,az,rz);
        vec3 cscan=cx*W.x+cy*W.y+cz*W.z;
        vec3 gradient=vec3(0.,gx.x,gx.y)*W.x+vec3(gy.x,0.,gy.y)*W.y+vec3(gz.x,gz.y,0.)*W.z;
        vec3 tangentGradient=gradient-N0*dot(gradient,N0);
        vec3 normalScan=normalize(N0+tangentGradient);
        albedo=mix(albedo,cscan,w);
        N=normalize(mix(N,normalScan,w));
        gritAO=mix(gritAO,dot(vec3(ax,ay,az),W),w);
        gritRough=mix(gritRough,dot(vec3(rx,ry,rz),W),w);
        gritWeight=mix(gritWeight,1.,w);
        snow*=1.-w;exposedIce*=1.-w;
      }}
    }}
  }}
'''
s=s.replace(marker,body+marker)
out=p/'cp070-source-material-template.html';out.write_text(s)
print(hashlib.sha256(out.read_bytes()).hexdigest(),out.stat().st_size)
