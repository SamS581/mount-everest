#!/usr/bin/env python3
"""Prepare separate native optional low-sun renderer template from exact CP050.
No source-day, historical/current weather or real route claim. No render."""
from pathlib import Path
import json
p=Path(__file__).parent
m=json.load(open(p/'data/cp064-analytic-sky.json'));D=json.load(open(p/'data/cp064-near-depth-report.json'));F=json.load(open(p/'data/cp064-far-depth-report.json'))
def vec(x):return 'vec3('+','.join(f'{v:.10f}' for v in x)+')'
def arr(values):return ','.join(vec(x) for x in values)
skyfn=r'''
uniform sampler2D CP065Sky;
float cp065Level(float h){return h<6500.?clamp((h-5000.)/1500.,0.,1.):1.+clamp((h-6500.)/2300.,0.,1.);}
vec3 cp065SkyLevel(vec3 ray,float i){
 float u=fract(atan(ray.x,-ray.z)/(2.*3.14159265359)+1.);
 float y=clamp((ray.y+.065)/1.065,0.5/64.,63.5/64.);
 return texture(CP065Sky,vec2(u,(i+y)/3.)).rgb;
}
vec3 cp065SkyLinear(vec3 ray,float h){
 float L=cp065Level(h),i=floor(L);return mix(cp065SkyLevel(ray,i),cp065SkyLevel(ray,min(2.,i+1.)),fract(L));
}
vec3 cp065Tone(vec3 energy){return pow(max(vec3(0.),energy)/(max(vec3(0.),energy)+vec3(.26)),vec3(.87));}
'''
ambient='\nvec3 cp065Direct(float h){vec3 A[3]=vec3[3]('+arr([x['direct_rgb'] for x in m['levels']])+');float L=cp065Level(h);int i=int(floor(L));return mix(A[i],A[min(i+1,2)],fract(L));}\n'
ambient+='vec3 cp065Diffuse(vec3 N,float h){vec3 C[27]=vec3[27]('+arr([x for level in m['levels'] for x in level['irradiance_basis']])+');float L=cp065Level(h);int i=int(floor(L)),j=min(i+1,2);float b[9]=float[9](1.,N.x,N.y,N.z,N.x*N.y,N.y*N.z,N.z*N.x,N.x*N.x-N.y*N.y,3.*N.z*N.z-1.);vec3 sum=vec3(0.);for(int k=0;k<9;k++)sum+=mix(C[9*i+k],C[9*j+k],fract(L))*b[k];return max(vec3(0.),sum);}\n'
shadow=r'''
uniform sampler2D CP065DepthNear,CP065DepthFar;
float cp065VisibilityMap(sampler2D M,float L,float step,int size,vec3 P,vec3 GN,vec3 S){
 const vec3 R=R_CONST,U=U_CONST;
 float ns=dot(GN,S);if(ns<=.08)return 0.;
 vec2 uv=(vec2(dot(P,R),dot(P,U))+L)/step-.5;ivec2 i=ivec2(floor(uv));vec2 f=fract(uv);
 if(any(lessThan(i,ivec2(0)))||any(greaterThanEqual(i,ivec2(size-1))))return -1.;
 float q=dot(P,S),occ=0.;
 for(int y=0;y<2;y++)for(int x=0;x<2;x++){
  ivec2 j=i+ivec2(x,y);vec3 raw=round(texelFetch(M,j,0).rgb*255.);
  float encoded=dot(raw,vec3(65536.,256.,1.));if(encoded<=0.)return -1.;
  vec2 delta=(vec2(j)-uv)*step;
  float receiver=q-clamp(dot(vec2(dot(GN,R),dot(GN,U)),delta)/ns,-3.*step,3.*step);
  float o=smoothstep(1.+.5*step,3.+.5*step,encoded/16.-350000.-receiver);
  occ+=o*(x==0?1.-f.x:f.x)*(y==0?1.-f.y:f.y);
 }
 return 1.-occ;
}
float cp065Visibility(vec3 P,vec3 GN,vec3 S){
 float v=cp065VisibilityMap(CP065DepthNear,22000.,14.3229166667,3072,P,GN,S);
 if(v<0.)v=cp065VisibilityMap(CP065DepthFar,165000.,161.1328125,2048,P,GN,S);
 return clamp(v,0.,1.); // unknown finite model support: ambient only
}
'''.replace('R_CONST',vec(D['basis_R'])).replace('U_CONST',vec(D['basis_U']))
aerial=r'''
// Same clear single-scattering environment; approximate per-channel extinction
// at fixed effective visible wavelengths. Numerical spherical path integrals,
// not a historical/local atmosphere or spectral multiple scatter solution.
vec3 cp065Tau(vec3 ray,float h,float distance){
 float R=6371000.,r=R+h;
 vec2 od=vec2(0.);
 for(int i=0;i<12;i++){
  float a=float(i)/12.,b=float(i+1)/12.;
  float x=distance*.5*(a*a+b*b);
  float dh=(x*x+2.*r*x*ray.y)/(sqrt(max(r*r+2.*r*x*ray.y+x*x,1.))+r);
  float y=max(0.,h+dh),ds=distance*(b*b-a*a);
  od+=ds*exp(-vec2(y/8000.,y/1200.));
 }
 return od.x*vec3(0.000008396,0.000013558,0.000027705)+od.y*vec3(.00000444);
}
vec3 cp065Aerial(vec3 surface,vec3 ray,float distance,float h){
 float r=6371000.+h,R=6371000.,top=R+60000.;
 float q=r*ray.y,hit=q*q-(r-R)*(r+R);
 float full=max(0.,-q+sqrt(max(0.,q*q+(top-r)*(top+r))));
 if(ray.y<0.&&hit>=0.)full=max(0.,-q-sqrt(hit));
 vec3 T=exp(-cp065Tau(ray,h,min(distance,full)));
 vec3 total=exp(-cp065Tau(ray,h,full));
 vec3 weight=clamp((1.-T)/max(vec3(.000001),1.-total),0.,1.);
 return surface*T+3.14159265359*cp065SkyLinear(ray,h)*weight;
}
'''
s=(p/'cp050-horizon-template.html').read_text()
marker='void main(){vec3 ray=normalize(F+R*q.x*A*T+U*q.y*T);';assert s.count(marker)==1
i=s.index(marker);j=s.index('}`);',i)
s=s[:i]+skyfn+ambient+'''void main(){
 vec3 ray=normalize(F+R*q.x*A*T+U*q.y*T);
 float h=max(0.,E.y+5000.);
 vec3 energy=3.14159265359*cp065SkyLinear(ray,h);
 float solarDisk=smoothstep(cos(.0054),cos(.0040),dot(ray,S));
 energy+=solarDisk*cp065Direct(h)*140000.;
 color=vec4(clamp(cp065Tone(energy),0.,1.),1.);
'''+s[j:]
marker='void main(){\n  vec3 N=normalize(nrm);';assert s.count(marker)==1
s=s.replace(marker,skyfn+ambient+shadow+aerial+marker)
a=s.index('  float visibleShade=shade;');b=s.index('  gl_FragDepth=',a)
s=s[:a]+'''  float visibleShade=cp065Visibility(p,normalize(nrm),S);
  float direct=max(dot(N,S),0.)*visibleShade;
  // Surface ambient occlusion remains geometry/material derived; no old
  // noon directional contact-shadow multiplier.
  float skyVisibility=gritAO;
  if(scannedRock.a>.001)skyVisibility*=mix(.84,1.,scannedRock.a);
  if(kind<.5){
    vec2 coords[4]=vec2[4](Patch0,Patch1,Patch2,Patch3);
    for(int panel=0;panel<4;panel++){
      vec2 uv=(p.xz-coords[panel])/(2.*PatchRadius)+.5;
      if(all(greaterThanEqual(uv,vec2(0.)))&&all(lessThanEqual(uv,vec2(1.)))){
        skyVisibility*=texture(ContactTex,vec2(uv.x,(uv.y+float(panel))/4.)).g;break;
      }
    }
  }
  float h=max(0.,p.y+5000.);
  vec3 sunlight=cp065Direct(h),ambientLight=cp065Diffuse(N,h)*skyVisibility;
  vec3 energy=albedo*(ambientLight+sunlight*direct);
  vec3 V=normalize(E-p),H=normalize(S+V);
  float snowSpec=snow*visibleShade*mix(.045,.030+.027*granular,nearPatch)*pow(max(dot(N,H),0.),mix(16.,24.+36.*granular,nearPatch));
  energy+=sunlight*(snowSpec+exposedIce*visibleShade*.06*pow(max(dot(N,H),0.),18.));
  float gritFresnel=.025+.035*pow(1.-max(dot(V,H),0.),5.);
  energy+=sunlight*gritWeight*gritFresnel*pow(max(dot(N,H),0.),mix(7.,36.,1.-gritRough))*direct*vec3(.38,.37,.35);
  vec3 ray=normalize(p-E);
  vec3 rgb=cp065Tone(cp065Aerial(energy,ray,d,max(0.,E.y+5000.)));
'''+s[b:]
(p/'cp065-low-sun-template.html').write_text(s)
print('native candidate template',len(s),'bytes; previous unchanged')
