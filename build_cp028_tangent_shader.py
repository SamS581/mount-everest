#!/usr/bin/env python3
"""One bounded physical projection/filter experiment; exact geometry/cameras."""
from pathlib import Path
import numpy as np,json
p=Path(__file__).parent;v=np.fromfile(p/'mesh-vb.bin','<f4').reshape(-1,8)
c=json.loads((p/'egl-camera.json').read_text())['vista'][0]
k=np.argmin((v[:,0]-c['x'])**2+(v[:,2]-c['z'])**2)
up=v[k,3:6].astype(float);up/=np.linalg.norm(up);t=np.array([1.,-up[0]/up[1],0.]);t/=np.linalg.norm(t);b=np.cross(t,up);b/=np.linalg.norm(b)
V=lambda q:'vec3('+','.join(f'{x:.8f}' for x in q)+')'
s=(p/'cp028-vista-template.html').read_text();i=s.index('vec3 nonPeriodicSnow')
code='''
// Fixed world physical tangent coordinates from the actual existing
// source DEM normal. Five-tap footprint approximation, avoiding the
// elongated isotropic mip appearance at grazing incidence.
vec3 vistaScan(sampler2D tex,vec2 uv){
 vec2 a=dFdx(uv),b=dFdy(uv),major=length(a)>length(b)?a:b,minor=length(a)>length(b)?b:a;
 float ratio=max(1.,length(major)/max(length(minor),.00001));
 vec2 shortMajor=major/max(1.,min(ratio,5.));
 vec3 z=vec3(0.);
 for(int k=0;k<5;k++){float q=(float(k)-2.)*.20;z+=textureGrad(tex,uv+major*q,shortMajor,minor).rgb*.20;}
 return z;
}
'''
s=s[:i]+code+s[i:]
needle='  float visibleShade=shade;'
effect='''
 // Specific foreground physical material, preserve the actual modeled
 // shape and ordinary unaffected scene materials. Use the true source
 // scan color/normal/AO with meter-scale coordinates and fixed basis.
 if(vistaLocal>.001&&kind<.995){
   vec3 T=TTT,B=BBB;
   vec2 uv1=vec2(dot(p,T),dot(p,B))/1.5;
   mat2 rot=mat2(.80,-.60,.60,.80);vec2 uv2=rot*uv1+vec2(.37,.23);
   float mix2=gritBlend(vec2(p.x*.237+4.,p.z*.211-6.));
   vec3 realColor=pow(mix(vistaScan(GritColor,uv1),vistaScan(GritColor,uv2),mix2),vec3(2.2));
   realColor=mix(realColor,vec3(dot(realColor,vec3(.2126,.7152,.0722))),.18);
   float g=vistaLocal*(1.-smoothstep(.10,.80,snow));
   albedo=mix(albedo,realColor,g*.96);
   vec3 n1=vistaScan(GritNormal,uv1),n2=vistaScan(GritNormal,uv2);
   vec2 dn=mix(n1.rg*2.-1.,transpose(rot)*(n2.rg*2.-1.),mix2);
   vec3 actualN=normalize(nrm);
   vec3 tangent=normalize(T-actualN*dot(T,actualN)),bitangent=normalize(cross(tangent,actualN));
   float normalFilter=1.-smoothstep(.18,1.3,footprint);
   N=normalize(mix(N,normalize(actualN+(tangent*dn.x+bitangent*dn.y)*normalFilter*.48),g*.96));
   vec3 a1=vistaScan(GritAux,uv1),a2=vistaScan(GritAux,uv2);
   gritAO=mix(gritAO,mix(a1.r,a2.r,mix2)*.64+.36,g);
   gritRough=mix(gritRough,mix(n1.b,n2.b,mix2),g);gritWeight=max(gritWeight,g);
 }
'''
effect=effect.replace('TTT',V(t)).replace('BBB',V(b));assert s.count(needle)==1;s=s.replace(needle,effect+needle)
(p/'cp028-tangent-template.html').write_text(s)
(p/'data/cp028-tangent-projection-report.json').write_text(json.dumps({'actual_source_vertex_normal':up.tolist(),'world_tangent':t.tolist(),'world_bitangent':b.tolist(),'orthogonality':float(np.dot(t,b)),'source_scan_width_m':1.5,'footprint_filter_taps':5,'scope':'Fixed source-normal visual material tangent, no new measured terrain, no modified geometry, camera or survey.'},indent=2)+'\n')
