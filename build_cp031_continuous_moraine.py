#!/usr/bin/env python3
"""Bounded candidate: continuous physical-scale generic CC0 debris surfaces."""
from pathlib import Path
import hashlib,json
base=Path(__file__).parent
src=(base/'cp022-day-template.html').read_text()
marker='  // Existing modeled boulders keep the same location/shape; show'
assert src.count(marker)==1
block=r'''
  // Continuous moraine material, not surveyed lithology or extra geometry.
  // Existing native 1.5m gravel and 8.1m marble scans remain physical scale.
  // Geographic historic debris/bare interpretation and source snow fraction
  // bound this material; no camera-specific projected imagery.
  if(GlacierMode>.5&&kind<.5){
    vec3 geomN=normalize(nrm);
    float radius=length(p.xz-Patch3);
    float continuity=smoothstep(18.,68.,radius)*(1.-smoothstep(600.,1300.,radius));
    float bareWeight=(1.-smoothstep(.12,.72,snow));
    float mapped=max(regionalDebris,historicDebris);
    float support=continuity*bareWeight*max(mapped,.85*(1.-smoothstep(300.,650.,radius)));
    if(support>.001){
      vec3 tw=pow(abs(geomN),vec3(5.));tw/=max(dot(tw,vec3(1.)),.0001);
      // Nonperiodic world coordinates. Existing near physical scale is
      // preserved, never enlarge individual stones with distance.
      vec2 qx=p.zy/1.5,qy=p.xz/1.5,qz=p.xy/1.5;
      mat2 rot=mat2(.80,-.60,.60,.80);
      float mixx=gritBlend(qx*.36),mixy=gritBlend(qy*.36),mixz=gritBlend(qz*.36);
      vec3 ca=mix(texture(GritColor,qx).rgb,texture(GritColor,rot*qx+vec2(.37,.23)).rgb,mixx);
      vec3 cb=mix(texture(GritColor,qy).rgb,texture(GritColor,rot*qy+vec2(.37,.23)).rgb,mixy);
      vec3 cc=mix(texture(GritColor,qz).rgb,texture(GritColor,rot*qz+vec2(.37,.23)).rgb,mixz);
      vec3 material=pow(ca*tw.x+cb*tw.y+cc*tw.z,vec3(2.2));
      material=mix(material,vec3(dot(material,vec3(.2126,.7152,.0722))),.14);
      material*=mix(vec3(1.),relativeTint,.22);
      vec3 cX=nonPeriodicCliff(p.zy/8.1),cY=nonPeriodicCliff(p.xz/8.1),cZ=nonPeriodicCliff(p.xy/8.1);
      float coarse=(cX.r*tw.x+cY.r*tw.y+cZ.r*tw.z)/max(.01,CliffMedian);
      float steep=smoothstep(.14,.60,1.-geomN.y);
      // Genuine broad-scan relative contrast. Never use larger gravel tiles
      // to manufacture subsource geometry. Preserve source spatial tint.
      float coarseWeight=(1.-smoothstep(4.,14.,footprint))*(.35+.35*steep);
      material*=mix(1.,clamp(coarse,.48,1.55),coarseWeight);
      float coverage=support*.88;
      albedo=mix(albedo,material,coverage);
      // Pull projected gradients onto the local terrain tangent. Fade
      // unresolved fine/mid detail with world-space pixel footprint.
      vec2 na=mix(texture(GritNormal,qx).rg*2.-1.,transpose(rot)*(texture(GritNormal,rot*qx+vec2(.37,.23)).rg*2.-1.),mixx);
      vec2 nb=mix(texture(GritNormal,qy).rg*2.-1.,transpose(rot)*(texture(GritNormal,rot*qy+vec2(.37,.23)).rg*2.-1.),mixy);
      vec2 nc=mix(texture(GritNormal,qz).rg*2.-1.,transpose(rot)*(texture(GritNormal,rot*qz+vec2(.37,.23)).rg*2.-1.),mixz);
      vec3 fineGrad=vec3(0.,na.y,na.x)*tw.x+vec3(nb.x,0.,nb.y)*tw.y+vec3(nc.x,nc.y,0.)*tw.z;
      vec2 cx=cX.gb*2.-1.,cy=cY.gb*2.-1.,cz=cZ.gb*2.-1.;
      vec3 coarseGrad=vec3(0.,cx.y,cx.x)*tw.x+vec3(cy.x,0.,cy.y)*tw.y+vec3(cz.x,cz.y,0.)*tw.z;
      vec3 delta=fineGrad*(.68*(1.-smoothstep(.045,.55,footprint)))+coarseGrad*(.66*(1.-smoothstep(1.,8.,footprint)));
      N=normalize(N+coverage*(delta-geomN*dot(delta,geomN)));
    }
  }
'''
out=src.replace(marker,block+marker)
(base/'cp031-continuous-template.html').write_text(out)
print(json.dumps({'base_sha256':hashlib.sha256(src.encode()).hexdigest(),'candidate_sha256':hashlib.sha256(out.encode()).hexdigest(),'patch_geometry_modified':False,'source_materials':['Rock Ground, 1.5m, CC0 Rob Tuytel','Marble Cliff 06, 8.1m, CC0 Amal Kumar']},indent=2))
