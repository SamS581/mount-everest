#!/usr/bin/env python3
from pathlib import Path
p=Path(__file__).parent
s=(p/'cp050-horizon-template.html').read_text()
s=s.replace('uniform sampler2D CP038Mask,HdrSky;','uniform sampler2D CP038Mask,HdrSky,CP052SunDepth;')
old='  float direct=max(dot(N,S),0.)*visibleShade;'
new='''  // Generic sun-depth comparison, conservative half-footprint + 1m
  // uncertainty and all four taps. Retain prior if uncertain.
  float highModel=smoothstep(7000.,8500.,E.y+5000.);
  vec3 R=vec3(.9497623041,0.,-.3129721483);
  vec3 U=vec3(-.2161041082,.7233420314,-.6558012809);
  vec3 gN=normalize(nrm);
  float ns=dot(gN,S);
  vec2 uvSun=(vec2(dot(p,R),dot(p,U))+22000.)/14.3229166667-.5;
  if(highModel>0. && VistaMode<.5 && ns>.15 && all(greaterThan(uvSun,vec2(1.))) && all(lessThan(uvSun,vec2(3070.)))){
    vec2 i=floor(uvSun);float q=dot(p,S);float occ=1.;
    for(int y=0;y<2;y++)for(int x=0;x<2;x++){
      vec2 j=i+vec2(float(x),float(y));vec2 delta=(j-uvSun)*14.3229166667;
      vec3 raw=round(texelFetch(CP052SunDepth,ivec2(j),0).rgb*255.);
      float encodedDepth=dot(raw,vec3(65536.,256.,1.));
      float receiver=q-clamp(dot(vec2(dot(gN,R),dot(gN,U)),delta)/ns,-42.96875,42.96875);
      float depth=encodedDepth/16.-350000.;
      occ=min(occ,encodedDepth>0.?smoothstep(8.1614583333,10.1614583333,depth-receiver):0.);
    }
    visibleShade=min(visibleShade,1.-occ*highModel);
  }
  float direct=max(dot(N,S),0.)*visibleShade;'''
assert old in s;s=s.replace(old,new)
(p/'cp052-conservative-template.html').write_text(s)
