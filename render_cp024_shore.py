#!/usr/bin/env python3
"""Actual EGL optional dated shore proof. Uses selected CP022 environment and
source-associated geometry; reflected terrain is actually rendered from a
mirrored scene camera, not background paint. No browser verification."""
from pathlib import Path
import sys
p=Path(__file__).parent
src=(p/'render_egl.py').read_text()
src=src.replace("src=(root/'index-template.html').read_text()","src=(root/'cp022-day-template.html').read_text()")
src=src.replace("shadow=np.fromfile(root/'shadow-raster.bin'","shadow=np.fromfile(root/('cp024-shore-shadow.bin' if detail else 'shadow-raster.bin')")
src=src.replace("n*n*camera.get('patchCount',3)*2","n*n*(5 if detail else camera.get('patchCount',3))*2")
src=src.replace("n,n*camera.get('patchCount',3),0","n,n*(5 if detail else camera.get('patchCount',3)),0")
src=src.replace("vb=np.fromfile(root/'mesh-vb.bin'","lake=True;detail='--baseline' not in __import__('sys').argv\nlakeInfo=json.loads((root/'data/cp024-shore-report.json').read_text())\nvb=np.fromfile(root/('cp024-shore-vb.bin' if detail else 'lake-vb.bin')")
src=src.replace("idx=np.fromfile(root/'mesh-idx.bin'","idx=np.fromfile(root/('cp024-shore-idx.bin' if detail else 'lake-idx.bin')")
src=src.replace("scanColor=np.fromfile(root/'scan-color.bin'","scanColor=np.fromfile(root/('cp024-shore-color.bin' if detail else 'lake-color.bin')")
src=src.replace("sky,terrain=program('sky'),program('terrain')","sky,terrain=program('sky'),program('terrain')")
# Branch shader is used only in optional scenery test; siblings remain pinned.
marker='    if context_mask and name=="terrain":'
insert='''    if name=="terrain" and lake:
        fs=fs.replace("uniform float SourceStrength", "uniform float ReflectPass,LakeLevel;uniform vec2 LakeSize;uniform float SourceStrength")
        fs=fs.replace("void main(){\\n  vec3 N=", """void main(){
  if(ReflectPass>.5&&p.y<LakeLevel+.02)discard;
  if(kind>2.5){
    vec3 view=normalize(E-p);
    // Irregular, world-fixed low-amplitude ripple slope. The reflected
    // color is a real second scene pass, not a painted mountain silhouette.
    vec2 wave=vec2(.55*sin(p.x*2.8+p.z*.91)+.28*sin(p.z*5.1-p.x*1.4),.42*sin(p.z*3.7+p.x*.43)+.31*sin(p.x*4.2-p.z*1.1));
    vec3 n=normalize(vec3(wave.x*.035,1.,wave.y*.035));
    float fresnel=.0204+.9796*pow(1.-clamp(dot(view,n),0.,1.),5.);
    vec2 uv=clamp(gl_FragCoord.xy/LakeSize+wave*.0015,vec2(.001),vec2(.999));
    vec3 reflected=texture(ContactTex,uv).rgb*.40;
    vec2 px=1./LakeSize;
    reflected+=.15*(texture(ContactTex,uv+vec2(px.x,0.)).rgb+texture(ContactTex,uv-vec2(px.x,0.)).rgb+texture(ContactTex,uv+vec2(0.,px.y)).rgb+texture(ContactTex,uv-vec2(0.,px.y)).rgb);
    vec3 body=vec3(.35,.59,.47);
    // Approximate turbid glacial color guided by the two satellite dates;
    // not an inferred depth or water chemistry. Low rough sun sparkle.
    vec3 h=normalize(view+S);float spec=pow(max(dot(n,h),0.),120.)*.19;
    vec3 rgb=mix(body,reflected,clamp(fresnel,.02,.97))+vec3(1.,.94,.79)*spec;
    color=vec4(clamp(rgb,0.,1.),1.);return;
  }
  vec3 N=""")
'''
shore_insert="""    if name=="terrain" and detail:
        fs=fs.replace("vec3 N=normalize(nrm);float alt=p.y+5000.;", "vec3 N=normalize(nrm);float alt=p.y+5000.;vec2 bankUV=(p.xz-vec2(-8841.6349,-354.34033))/vec2(84.366745,50.620047);float bankEdge=smoothstep(0.,.045,min(min(bankUV.x,1.-bankUV.x),min(bankUV.y,1.-bankUV.y)));float shoreWet=bankEdge*(1.-smoothstep(.10,1.25,p.y-LakeLevel));")
        fs=fs.replace("float closeBody=(1.-smoothstep(18.,100.,length(p.xz-Patch3)));", "float closeBody=max(1.-smoothstep(18.,100.,length(p.xz-Patch3)),bankEdge);")
        fs=fs.replace("length(p.xz-Patch3)<80.){", "(length(p.xz-Patch3)<80.||bankEdge>.01)){")
        fs=fs.replace("float visibleShade=shade;", "albedo*=mix(1.,.61,shoreWet);float visibleShade=shade;")
        fs=fs.replace("(uv.y+float(panel))/4.", "(uv.y+float(panel))/5.")
        fs=fs.replace("float skyVisibility=sky/max", "if(kind<.995&&bankEdge>.001){vec2 localBank=texture(ContactTex,vec2(bankUV.x,(bankUV.y+4.)/5.)).rg;direct*=localBank.r;sky*=localBank.g;}float skyVisibility=sky/max")
        fs=fs.replace("energy+=gritWeight*gritFresnel*lobe*direct*vec3(.38,.37,.35);","energy+=gritWeight*gritFresnel*lobe*direct*vec3(.38,.37,.35);energy+=shoreWet*pow(max(dot(N,H),0.),48.)*direct*vec3(.035,.036,.038);")
"""
assert marker in src;src=src.replace(marker,insert+shore_insert+marker)
hdr_marker="getError=g('GetError'"
hi=src.index(hdr_marker)
src=src[:hi]+"""contactTexId=tex.value
hdr=json.loads((root/'data/cp022-sky-hdr.json').read_text());a=np.frombuffer(base64.b64decode(hdr['b64']),np.uint8)
tex=U();genTex(1,C.byref(tex));activeTex(0x84C0+16);bindTex(0x0DE1,tex.value);pixelStore(0x0CF5,1);texImage(0x0DE1,0,0x8051,hdr['width'],hdr['height'],0,0x1907,0x1401,P(a.ctypes.data))
for name,value in [(0x2801,0x2601),(0x2800,0x2601),(0x2802,0x2901),(0x2803,0x812F)]:texParam(0x0DE1,name,value)
"""+src[hi:]
start=src.index('tx,tz=camera[\'target\']');src=src[:start]+'''
tx,tz=camera['target']
reports=[];shadowTex=contactTexId
if lake:
    reflectionTex=U();genTex(1,C.byref(reflectionTex));activeTex(0x84C2);bindTex(0x0DE1,reflectionTex.value)
    for name,value in [(0x2801,0x2601),(0x2800,0x2601),(0x2802,0x812F),(0x2803,0x812F)]:texParam(0x0DE1,name,value)
level=lakeInfo['estimated_water_surface_m']-5000.
for j,view in enumerate(json.loads((root/'data/cp024-camera-screen.json').read_text())['views'] if '--screened-view' in __import__('sys').argv else lakeInfo['views']):
    px,pz,eye=view['x'],view['z'],view['eye'];yaw=view['yaw'];pitch=view['pitch']
    forward=norm([math.sin(yaw)*math.cos(pitch),math.sin(pitch),-math.cos(yaw)*math.cos(pitch)]);right=norm(np.cross(forward,[0,1,0]));up=np.cross(right,forward)
    def pass_scene(reflection):
        viewport(0,0,W,H);clearColor(.1,.2,.3,1.);clear(0x4000|0x100)
        vflip=np.array([1,-1,1]);f=forward*vflip if reflection else forward;u=up*vflip if reflection else up;e=(px,2*level-eye,pz) if reflection else (px,eye,pz)
        activeTex(0x84C2);bindTex(0x0DE1,shadowTex)
        for program_,env in [(sky,False),(terrain,True)]:
            use(program_)
            if env:enable(0x0B71)
            else:disable(0x0B71)
            for name,vec in {'F':f,'R':right,'U':u,'S':sun,'E':e}.items():
                loc=getuni(program_,name.encode())
                if loc>=0:u3(loc,*vec)
            u1(getuni(program_,b'VistaMode'),0);u1(getuni(program_,b'GlacierMode'),1);u1(getuni(program_,b'A'),W/H);u1(getuni(program_,b'T'),math.tan(math.pi*view['vfov']/360))
            if env:
                for unit,name in enumerate(('SnowTex','RockTex','ContactTex','SatelliteMask','SatelliteTint','LocalSnow','MountainMask','MountainTint','CliffTex','WestMask','WestTint','WestShadow','GritColor','GritNormal','GritAux','GlacierContext')):uInt(getuni(program_,name.encode()),unit)
                u1(getuni(program_,b'CliffMedian'),cliff['median_luminance']);u1(getuni(program_,b'MountainStrength'),1);u1(getuni(program_,b'SourceStrength'),1)
                for i,point in enumerate(camera['points']):u2(getuni(program_,f'Patch{i}'.encode()),*point)
                u1(getuni(program_,b'PatchRadius'),camera['patchRadius']);u2(getuni(program_,b'MatMedian'),materials['snow_02']['median_luminance'],materials['rocks_ground_01']['median_luminance'])
                if lake:u1(getuni(program_,b'ReflectPass'),float(reflection));u1(getuni(program_,b'LakeLevel'),level);u2(getuni(program_,b'LakeSize'),W,H)
                drawEl(4,lakeInfo['terrain_index_count'] if detail else lakeInfo['baseline_terrain_index_count'],0x1405,None)
            else:uInt(getuni(program_,b'HdrSky'),16);drawArr(4,0,3)
        if not reflection and lake:
            activeTex(0x84C2);bindTex(0x0DE1,reflectionTex.value);use(terrain);enable(0x8037);g('PolygonOffset',None,[F,F])(-1.,-2.);drawEl(4,lakeInfo['water_index_count'],0x1405,P((lakeInfo['terrain_index_count'] if detail else lakeInfo['baseline_terrain_index_count'])*4));disable(0x8037)
        finish();pix=np.empty((H,W,4),dtype=np.uint8);readPix(0,0,W,H,0x1908,0x1401,P(pix.ctypes.data));assert getError()==0
        return pix
    if lake:
        reflection=pass_scene(True);activeTex(0x84C2);bindTex(0x0DE1,reflectionTex.value);texImage(0x0DE1,0,0x8058,W,H,0,0x1908,0x1401,P(reflection.ctypes.data))
        Image.fromarray(np.flipud(reflection[:,:,:3])).save(root/f"egl-cp024-{'screened-' if '--screened-view' in __import__('sys').argv else ''}{'detail' if detail else 'baseline'}-reflection-{j+1}.png")
    pix=pass_scene(False);rgb=np.flipud(pix[:,:,:3]);prefix='egl-cp024-'+('screened-' if '--screened-view' in __import__('sys').argv else '')+('detail' if detail else 'baseline');Image.fromarray(rgb).save(root/f'{prefix}-{j+1}.png');reports.append({'frame':j+1,'translation_m':view['translated_m'],'eye_height_on_candidate_m':view.get('candidate_eye_clearance_m',1.65),'reflection_pass':lake,'gl_error':0});print(reports[-1],flush=True)
(root/f'{prefix}-report.json').write_text(json.dumps({'renderer':getstr(0x1F01).decode(),'frames':reports,'scope':'Actual native EGL; no browser runtime verified. Dated visual interpretation only.'},indent=2)+'\\n')
'''
exec(compile(src,'<CP024 native EGL>', 'exec'),{'__file__':str(p/'render_egl.py')})
