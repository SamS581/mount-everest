#!/usr/bin/env python3
"""Whole-region generic physical scans on adaptive historic scene."""
import re,json
from pathlib import Path
p=Path(__file__).parent;d=p/'data';a=json.loads((d/'historic-terrain-study.json').read_text());s=json.loads((d/'lod-report.json').read_text())['step_m'];o=511
x0=(a['C0']-o)*s;z0=(a['R0']-o)*s;wd=(a['C1']-a['C0'])*s;ht=(a['R1']-a['R0'])*s
t=(p/'historic-1984-template.html').read_text()
start=t.index('const terrain=prog(header+\x60');match=re.search(r'const terrain=prog\(header\+\x60(.*?)\x60,header\+\x60(.*?)\x60\);',t,re.S);assert match
frag='''
in vec3 p,nrm;in float shade,d,kind;out vec4 color;
uniform vec3 S,E;uniform sampler2D SnowTex,RockTex,SatelliteMask,CliffTex,GritColor,GritNormal,GritAux;
uniform vec2 MatMedian;uniform float CliffMedian;
float hash30(vec3 x){x=fract(x*.1031);x+=dot(x,x.yxz+33.33);return fract((x.x+x.y)*x.z);}
float noise30(vec3 p){vec3 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(mix(hash30(i),hash30(i+vec3(1,0,0)),f.x),mix(hash30(i+vec3(0,1,0)),hash30(i+vec3(1,1,0)),f.x),f.y),mix(mix(hash30(i+vec3(0,0,1)),hash30(i+vec3(1,0,1)),f.x),mix(hash30(i+vec3(0,1,1)),hash30(i+vec3(1,1,1)),f.x),f.y),f.z);}
vec3 samplePacked30(sampler2D tex,vec2 uv,float tag){
 // Two fixed rotated source scans and slowly varying world-space blend:
 // exact advertised physical texture scale, no photo projection.
 mat2 r=mat2(.80,-.60,.60,.80);vec3 a=texture(tex,uv).rgb,b=texture(tex,r*uv+vec2(.37,.83)).rgb;
 b.gb=transpose(r)*(b.gb*2.-1.)*.5+.5;
 return mix(a,b,smoothstep(.22,.78,noise30(vec3(uv*.29,tag))));
}
vec3 sampleColor30(sampler2D tex,vec2 uv,float tag){
 mat2 r=mat2(.80,-.60,.60,.80);vec3 a=texture(tex,uv).rgb,b=texture(tex,r*uv+vec2(.37,.83)).rgb;
 return mix(a,b,smoothstep(.22,.78,noise30(vec3(uv*.29,tag))));
}
vec3 sampleNormal30(vec2 uv,float tag){
 mat2 r=mat2(.80,-.60,.60,.80);vec3 a=texture(GritNormal,uv).rgb,b=texture(GritNormal,r*uv+vec2(.37,.83)).rgb;
 b.rg=transpose(r)*(b.rg*2.-1.)*.5+.5;
 return mix(a,b,smoothstep(.22,.78,noise30(vec3(uv*.29,tag))));
}
void main(){
 vec3 N0=normalize(nrm);float alt=p.y+5000.;float fp=max(length(dFdx(p)),length(dFdy(p)));
 vec2 ctx=(p.xz-vec2(X0,Z0))/vec2(WIDTH,HEIGHT);
 vec3 m=texture(SatelliteMask,clamp(ctx,0.,1.)).rgb;
 float edge=smoothstep(0.,.03,min(min(ctx.x,1.-ctx.x),min(ctx.y,1.-ctx.y)));
 float support=edge*m.b;
 // Old dated source *geometry*, not optical/observed historical class.
 float geomSnow=smoothstep(.40,.83,N0.y);
 float snow=mix(geomSnow,.35*geomSnow+.65*m.r,support);
 // Broad inferred rock terrain roughness, not physical geological mapping.
 float roughMountain=m.g*support;
 vec3 w=pow(abs(N0),vec3(4.));w/=max(dot(w,vec3(1.)),1e-5);
 vec3 pX=p.zy,pY=p.xz,pZ=p.xy;
 // Actual generic snow scan at 2m source width, physically filtered by mip
 // rather than enlarging source textures into distant landmark patterns.
 vec3 sx=samplePacked30(SnowTex,pX.xy/2.,4.2),sy=samplePacked30(SnowTex,pY.xy/2.,5.8),sz=samplePacked30(SnowTex,pZ.xy/2.,10.4);
 float snowL=clamp((sx.r*w.x+sy.r*w.y+sz.r*w.z)/max(.01,MatMedian.x),.56,1.23);
 vec3 snowColor=vec3(.76,.79,.82)*pow(vec3(snowL),vec3(1.65));
 vec2 snx=sx.gb*2.-1.,sny=sy.gb*2.-1.,snz=sz.gb*2.-1.;
 vec3 snowN=vec3(0.,snx.y,snx.x)*w.x+vec3(sny.x,0.,sny.y)*w.y+vec3(snz.x,snz.y,0.)*w.z;
 // Actual CC0 grey-brown rock-ground scan, full color and normals.
 vec3 gx=sampleColor30(GritColor,pX.xy/1.5,31.2),gy=sampleColor30(GritColor,pY.xy/1.5,32.1),gz=sampleColor30(GritColor,pZ.xy/1.5,38.4);
 vec3 grit=pow(gx*w.x+gy*w.y+gz*w.z,vec3(2.2));
 grit=mix(grit,vec3(dot(grit,vec3(.2126,.7152,.0722))),.36);
 // Actual 8.1m generic cliff scan: source relative surface variation
 // and normal shape, not measured Everest lithology or terrain elevation.
 vec3 cx=samplePacked30(CliffTex,pX.xy/8.1,17.2),cy=samplePacked30(CliffTex,pY.xy/8.1,18.1),cz=samplePacked30(CliffTex,pZ.xy/8.1,19.4);
 float cliffL=clamp((cx.r*w.x+cy.r*w.y+cz.r*w.z)/max(.01,CliffMedian),.46,1.60);
 float cliff=smoothstep(.16,.67,1.-N0.y);
 vec3 rock=grit*mix(1.,pow(cliffL,1.35),cliff*.88);
 rock*=mix(1.12,.88,roughMountain*.60);
 vec3 albedo=mix(clamp(rock,.025,.64),clamp(snowColor,.22,.99),snow);
 vec3 n1=sampleNormal30(pX.xy/1.5,31.2),n2=sampleNormal30(pY.xy/1.5,32.1),n3=sampleNormal30(pZ.xy/1.5,38.4);
 vec2 ax=n1.rg*2.-1.,ay=n2.rg*2.-1.,az=n3.rg*2.-1.;
 vec3 fineN=vec3(0.,ax.y,ax.x)*w.x+vec3(ay.x,0.,ay.y)*w.y+vec3(az.x,az.y,0.)*w.z;
 vec2 c1=cx.gb*2.-1.,c2=cy.gb*2.-1.,c3=cz.gb*2.-1.;
 vec3 cliffN=vec3(0.,c1.y,c1.x)*w.x+vec3(c2.x,0.,c2.y)*w.y+vec3(c3.x,c3.y,0.)*w.z;
 vec3 dn=mix(fineN*(1.-smoothstep(.16,1.1,fp)),cliffN*(1.-smoothstep(1.3,6.,fp)),cliff*.9)*(1.-snow)
 +snowN*(1.-smoothstep(.15,1.35,fp))*snow;
 vec3 N=normalize(N0+(dn-N0*dot(dn,N0))*.65);
 vec3 au=sampleColor30(GritAux,pX.xy/1.5,31.2)*w.x+sampleColor30(GritAux,pY.xy/1.5,32.1)*w.y+sampleColor30(GritAux,pZ.xy/1.5,38.4)*w.z;
 float ao=mix(1.,.45+.55*au.r,(1.-snow)*(1.-cliff*.7));
 // Existing historic lighting and display curve, no further atmospheric
 // experiment. Actual geometric shade and normal, generic weak sheen.
 float direct=max(dot(N,S),0.)*shade,sky=(.16+.19*max(N.y,0.))*ao;
 vec3 energy=albedo*(vec3(.52,.73,1.)*sky+vec3(1.2,1.10,.96)*direct);
 vec3 V=normalize(E-p);vec3 H=normalize(V+S);
 float rough=mix(.91,n1.b*w.x+n2.b*w.y+n3.b*w.z,1.-snow);
 energy+=vec3(1.,.94,.83)*pow(max(dot(N,H),0.),mix(10.,36.,1.-rough))*shade*.028*mix(.55,1.,snow);
 vec3 rgb=pow(energy/(energy+.26),vec3(.87));
 float h=max(0.,(E.y+p.y)*.5+5000.);float air=1.-exp(-d*exp(-(h-3500.)/8000.)/21000.);
 vec3 ray=normalize(p-E);float mie=pow(max(dot(ray,S),0.),8.);
 rgb=mix(rgb,vec3(.53,.68,.86)+vec3(.13,.08,.025)*mie,air*.76);
 color=vec4(clamp(rgb,0.,1.),1.);
}
'''
# pX/pY/pZ are vec2, declaration corrected to match world planes.
frag=frag.replace('vec3 pX=p.zy,pY=p.xz,pZ=p.xy;', 'vec2 pX=p.zy,pY=p.xz,pZ=p.xy;')
for k,v in [('X0',x0),('Z0',z0),('WIDTH',wd),('HEIGHT',ht)]:frag=frag.replace(k,f'{v:.8f}')
t=t[:match.start()]+'const terrain=prog(header+\x60'+match.group(1)+'\x60,header+\x60'+frag+'\x60);'+t[match.end():]
(p/'cp030-historic-material-template.html').write_text(t)
