#!/usr/bin/env python3
"""Physically qualified far context, separate native-only variants. The
original local shader remains byte exact; approximate distance extinction
scopes to added geography only, not an actual local weather reconstruction.
"""
from pathlib import Path
p=Path(__file__).parent
s=(p/'cp038-transition-template.html').read_text()
# Full far context needs accurate depth ordering over eight decades.
# Existing near clip retained; fragment log-depth gives stable far ordering
# rather than changing local depth precision by a coarse long z buffer.
s=s.replace('out float d;out float kind;out vec4 scannedRock;','out float d;out float kind;out vec4 scannedRock;out float cp041ViewDepth;')
s=s.replace('float z=dot(k,F);d=length(k);','float z=dot(k,F);cp041ViewDepth=z;d=length(k);')
s=s.replace('float near=.25,far=42000.;','float near=.25,far=260000.;')
s=s.replace('in float shade,d,kind;in vec4 scannedRock;','in float shade,d,kind;in vec4 scannedRock;in float cp041ViewDepth;')
s=s.replace('uniform sampler2D CP038Mask;','uniform sampler2D CP038Mask,HdrSky;')
# Exact same sky expression as selected sky shader for distant scattering
# endpoint; far surfaces therefore tend to that actual generic sky radiance.
mark='void main(){\n  vec3 N=normalize(nrm);float alt=p.y+5000.;';assert mark in s
sky='''vec3 cp041Sky(vec3 ray){
 if(VistaMode>.5){float k=pow(max(0.,ray.y),.53);vec3 horizon=mix(vec3(.65,.78,.90),vec3(.30,.49,.70),VistaMode),zenith=mix(vec3(.075,.235,.48),vec3(.018,.07,.17),VistaMode);vec3 tint=mix(horizon,zenith,k);float mu=max(dot(ray,S),0.);tint+=vec3(.26,.17,.08)*pow(mu,55.);tint+=vec3(.64,.54,.34)*smoothstep(.99988,.99996,mu);return clamp(tint,0.,1.);}
 float az=atan(ray.x,-ray.z)/(2.*3.14159265)+.5;
 float elevation=asin(clamp(ray.y,0.,1.));
 float v=clamp((1.-elevation/(.5*3.14159265))*.5,.00098,.49902)+VistaMode*.5;
 return clamp(texture(HdrSky,vec2(az,v)).rgb,0.,1.);
}
void main(){
  vec3 N=normalize(nrm);
  vec2 cp041World=p.xz-vec2(-33.74609375);
  float cp041Ring=max(abs(cp041World.x),abs(cp041World.y));
  float cp041Far=smoothstep(17210.8164,19910.8164,cp041Ring);
  // Compare flat and curved alternatives without interpreting model
  // tangent sag as true geodetic source elevation or actual terrain change.
  float cp041Sag=CP041_CURVE*dot(cp041World,cp041World)/(2.*6371000.)*smoothstep(17210.8164,29210.8164,cp041Ring);
  float alt=p.y+5000.+cp041Sag;
  float cp041Source=SourceStrength*(1.-cp041Far);
'''
s=s.replace(mark,sky)
a=s.index('  float rough=fbm(p*.022)');b=s.index('  color=vec4(clamp(rgb,0.,1.),1.);',a)
main=s[a:b].replace('SourceStrength','cp041Source')
s=s[:a]+main+s[b:]
# Same original sky/fog inside local square. For added geography use
# analytically averaged exponential air density along a straight local ray,
# approximate effective extinction 1/21km at reference 3500m; not a measured
# profile or standardized weather. Approach exact generic sky radiance at
# optically thick distance, without cutting or fading arbitrary terrain.
s=s.replace('  vec3 rgb=pow(energy/(energy+mix(.26,.19,VistaMode)),vec3(.87));','  vec3 rgb=pow(energy/(energy+mix(.26,.19,VistaMode)),vec3(.87));vec3 cp041Unfogged=rgb;')
mark='  color=vec4(clamp(rgb,0.,1.),1.);'
assert s.count(mark)==1
s=s.replace(mark,'''  if(cp041Far>.001){
    float a=(E.y+5000.-3500.)/8000.,b=(alt-3500.)/8000.;
    float rho=abs(b-a)<.001?exp(-a):(exp(-a)-exp(-b))/(b-a);
    float tau=d*max(.0001,rho)/21000.;
    vec3 physicalFar=mix(cp041Unfogged,cp041Sky(ray),1.-exp(-tau));
    rgb=mix(rgb,physicalFar,cp041Far);
  }
  gl_FragDepth=log2(1.+max(.0,cp041ViewDepth))/log2(260001.);
'''+mark)
for label,val in [('flat','0.'),('curved','1.')]:
 (p/f'cp041-{label}-template.html').write_text(s.replace('CP041_CURVE',val))
