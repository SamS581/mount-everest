#!/usr/bin/env python3
"""Native EGL scenic-only season-inspired camp, using existing exact CP022
terrain and sky, local spring context, geometry and generic physical textile.
No real-world camp logistics, access or navigation."""
from pathlib import Path
p=Path(__file__).parent;src=(p/'render_egl.py').read_text()
src=src.replace("vb=np.fromfile(root/'mesh-vb.bin'","detail='--baseline' not in __import__('sys').argv\ninfo=json.loads((root/'data/cp025-camp-report.json').read_text())\nvb=np.fromfile(root/('cp025-camp-vb.bin' if detail else 'mesh-vb.bin')")
src=src.replace("idx=np.fromfile(root/'mesh-idx.bin'","idx=np.fromfile(root/('cp025-camp-idx.bin' if detail else 'mesh-idx.bin')")
src=src.replace("scanColor=np.fromfile(root/'scan-color.bin'","scanColor=np.fromfile(root/('cp025-camp-color.bin' if detail else 'scan-color.bin')")
src=src.replace("src=(root/'index-template.html').read_text()","src=(root/'cp022-day-template.html').read_text()")
src=src.replace("shadow=np.fromfile(root/'shadow-raster.bin'","shadow=np.fromfile(root/('cp025-camp-material-atlas.bin' if detail else 'cp025-base-material-atlas.bin')")
src=src.replace("n*n*camera.get('patchCount',3)*2","n*n*5*4").replace("0x822B,n,n*camera.get('patchCount',3),0,0x8227","0x8058,n,n*5,0,0x1908")
marker='    if context_mask and name=="terrain":'
shader_insert='''    if name=="terrain":
        fs=fs.replace("void main(){\\n  vec3 N=", """void main(){
  if(kind>3.5){
    vec3 N=normalize(nrm);vec3 V=normalize(E-p);vec3 H=normalize(S+V);
    vec3 w=pow(abs(N),vec3(4.));w/=max(dot(w,vec3(1.)),.00001);
    // Generic captured textile normal/grain at its real 0.3m repeat scale.
    vec4 a=texture(ContactTex,p.zy/.3),b=texture(ContactTex,p.xz/.3),c=texture(ContactTex,p.xy/.3);
    float rel=clamp(2.*(a.r*w.x+b.r*w.y+c.r*w.z),.63,1.36);
    float rough=clamp(a.a*w.x+b.a*w.y+c.a*w.z,.4,.98);
    vec2 aa=a.gb*2.-1.,bb=b.gb*2.-1.,cc=c.gb*2.-1.;
    vec3 perturb=vec3(0.,aa.y,aa.x)*w.x+vec3(bb.x,0.,bb.y)*w.y+vec3(cc.x,cc.y,0.)*w.z;
    float micro=(1.-smoothstep(.006,.04,length(dFdx(p))+length(dFdy(p))));
    N=normalize(N+(perturb-N*dot(perturb,N))*micro*.28);
    vec3 albedo=scannedRock.rgb*mix(1.,rel,micro*.80);
    // Generic thin cloth appearance, diffuse HDR light plus bounded
    // approximate transmission and dielectric highlights; not measured tent fabric.
    float dl=max(dot(N,S),0.)*shade;float transmission=max(dot(-N,S),0.)*shade;
    vec3 solar=vec3(.97803765,.98647280,.89958497);
    vec3 energy=albedo*(hdrIrradiance(N)*.92+solar*dl+solar*transmission*.18);
    float spec=.027*pow(max(dot(N,H),0.),mix(28.,7.,rough))*dl;
    energy+=solar*spec;
    vec3 rgb=pow(energy/(energy+.26),vec3(.87));
    color=vec4(clamp(rgb,0.,1.),1.);return;
  }
  vec3 N=""")
        fs=fs.replace("float alt=p.y+5000.;","float alt=p.y+5000.;vec2 campUV=(p.xz-vec2(-6664.9729,-1349.8679))/vec2(134.9868,101.2401);float campEdge=smoothstep(0.,.075,min(min(campUV.x,1.-campUV.x),min(campUV.y,1.-campUV.y)));vec4 campSeason=texture(ContactTex,vec2(campUV.x,(campUV.y+4.)/5.));")
        fs=fs.replace("float exposedIce=smoothstep(1.2,1.8,kind);","snow=mix(snow,campSeason.b,campSeason.a*campEdge);float exposedIce=smoothstep(1.2,1.8,kind);")
        fs=fs.replace("snow=mix(snow,0.,clamp(kind,0.,1.));","snow=mix(snow,0.,clamp(kind,0.,1.)*(kind<.995?1.-campEdge:1.));")
        fs=fs.replace("float closeBody=(1.-smoothstep(18.,100.,length(p.xz-Patch3)));","float closeBody=max(1.-smoothstep(18.,100.,length(p.xz-Patch3)),campEdge);")
        fs=fs.replace("length(p.xz-Patch3)<80.){","(length(p.xz-Patch3)<80.||campEdge>.01)){")
        fs=fs.replace("(uv.y+float(panel))/4.","(uv.y+float(panel))/5.")
        fs=fs.replace("float skyVisibility=sky/max","if(kind<.995&&campEdge>.001){direct*=campSeason.r;sky*=campSeason.g;}float skyVisibility=sky/max")
'''
assert marker in src;src=src.replace(marker,shader_insert+marker)
i=src.index("getError=g('GetError'");src=src[:i]+'''contactTexId=tex.value
skyMat=json.loads((root/'data/cp022-sky-hdr.json').read_text());a=np.frombuffer(base64.b64decode(skyMat['b64']),np.uint8)
tex=U();genTex(1,C.byref(tex));activeTex(0x84C0+16);bindTex(0x0DE1,tex.value);pixelStore(0x0CF5,1);texImage(0x0DE1,0,0x8051,skyMat['width'],skyMat['height'],0,0x1907,0x1401,P(a.ctypes.data))
for name,value in [(0x2801,0x2601),(0x2800,0x2601),(0x2802,0x2901),(0x2803,0x812F)]:texParam(0x0DE1,name,value)
cloth=json.loads((root/'data/cp025-fabric-material.json').read_text());a=np.frombuffer(base64.b64decode(cloth['b64']),np.uint8)
clothTex=U();genTex(1,C.byref(clothTex));activeTex(0x84C2);bindTex(0x0DE1,clothTex.value);pixelStore(0x0CF5,1);texImage(0x0DE1,0,0x8058,cloth['width'],cloth['height'],0,0x1908,0x1401,P(a.ctypes.data))
for name,value in [(0x2801,0x2703),(0x2800,0x2601),(0x2802,0x2901),(0x2803,0x2901)]:texParam(0x0DE1,name,value)
mipmap(0x0DE1)
'''+src[i:]
start=src.index('tx,tz=camera[\'target\']');src=src[:start]+'''
reports=[]
views=list(info['views']);v0=dict(views[0]);nearest=min(info['tents'],key=lambda t:math.hypot(t['x']-v0['x'],t['z']-v0['z']));v0['yaw']=math.atan2(nearest['x']-v0['x'],-(nearest['z']-v0['z']));v0['vfov']=43.;v0['pitch']=-.08;views.append(v0)
for j,view in enumerate(views):
    px,pz,eye=view['x'],view['z'],view['eye'];yaw=view['yaw'];pitch=view['pitch']
    forward=norm([math.sin(yaw)*math.cos(pitch),math.sin(pitch),-math.cos(yaw)*math.cos(pitch)]);right=norm(np.cross(forward,[0,1,0]));up=np.cross(right,forward)
    viewport(0,0,W,H);clearColor(.1,.2,.3,1.);clear(0x4000|0x100);activeTex(0x84C2);bindTex(0x0DE1,contactTexId)
    for program_,env in [(sky,False),(terrain,True)]:
        use(program_)
        if env:enable(0x0B71)
        else:disable(0x0B71)
        for name,vec in {'F':forward,'R':right,'U':up,'S':sun,'E':(px,eye,pz)}.items():
            loc=getuni(program_,name.encode())
            if loc>=0:u3(loc,*vec)
        u1(getuni(program_,b'VistaMode'),0);u1(getuni(program_,b'GlacierMode'),1);u1(getuni(program_,b'A'),W/H);u1(getuni(program_,b'T'),math.tan(math.pi*view['vfov']/360))
        if env:
            for unit,name in enumerate(('SnowTex','RockTex','ContactTex','SatelliteMask','SatelliteTint','LocalSnow','MountainMask','MountainTint','CliffTex','WestMask','WestTint','WestShadow','GritColor','GritNormal','GritAux','GlacierContext')):uInt(getuni(program_,name.encode()),unit)
            u1(getuni(program_,b'CliffMedian'),cliff['median_luminance']);u1(getuni(program_,b'MountainStrength'),1);u1(getuni(program_,b'SourceStrength'),1)
            for i,point in enumerate(camera['points']):u2(getuni(program_,f'Patch{i}'.encode()),*point)
            u1(getuni(program_,b'PatchRadius'),camera['patchRadius']);u2(getuni(program_,b'MatMedian'),materials['snow_02']['median_luminance'],materials['rocks_ground_01']['median_luminance'])
            drawEl(4,info['ground_index_count'] if detail else idx.size,0x1405,None)
            if detail:activeTex(0x84C2);bindTex(0x0DE1,clothTex.value);drawEl(4,info['fabric_index_count'],0x1405,P(info['ground_index_count']*4))
        else:uInt(getuni(program_,b'HdrSky'),16);drawArr(4,0,3)
    finish();pix=np.empty((H,W,4),dtype=np.uint8);readPix(0,0,W,H,0x1908,0x1401,P(pix.ctypes.data));assert getError()==0
    rgb=np.flipud(pix[:,:,:3]);prefix='egl-cp025-camp' if detail else 'egl-cp025-spring-baseline';Image.fromarray(rgb).save(root/f'{prefix}-{j+1}.png')
    reports.append({'view':j+1,'translation_m':view['translated_m'],'candidate_eye_height_m':1.65,'baseline_eye_height_m':1.65+view['baseline_ground_delta_m'],'glError':0});print(reports[-1],flush=True)
(root/f'{prefix}-report.json').write_text(json.dumps({'renderer':getstr(0x1F01).decode(),'frames':reports,'scope':'Actual native EGL; same spring source context, no browser or actual camp claims.'},indent=2)+'\\n')
'''
exec(compile(src,'<CP025 native EGL>','exec'),{'__file__':str(p/'render_egl.py')})
