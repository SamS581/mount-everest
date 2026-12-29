#!/usr/bin/env python3
"""Offscreen EGL/GLES3 validation of the browser GLSL, without a browser.
Generated actual terrain view, not a reference photograph or browser screenshot.
"""
import os
os.environ.setdefault('LIBGL_ALWAYS_SOFTWARE','1')
os.environ.setdefault('EGL_PLATFORM','surfaceless')
os.environ.setdefault('LP_NUM_THREADS','2')
import ctypes as C,math,json,re,base64,gzip
from pathlib import Path
import numpy as np
from PIL import Image
root=Path(__file__).parent
d=json.loads((root/'data/lod-report.json').read_text())
materials=json.loads((root/'data/materials.json').read_text())
historic_mode=__import__('sys').argv[1] if len(__import__('sys').argv)>1 else 'fine'
assert historic_mode in ('fine','decimated','current')
vb=np.fromfile(root/f'cp016-{historic_mode}-vb.bin',dtype='<f4').reshape(-1,8)
idx=np.fromfile(root/f'cp016-{historic_mode}-idx.bin',dtype='<u4')
camera=json.loads((root/f'cp016-{historic_mode}-camera.json').read_text())
def norm(x):
    a=np.array(x,dtype=np.float64);return a/np.maximum(np.linalg.norm(a,axis=-1,keepdims=True),1e-9)
sun=norm(d["sun_east_up_south"])
satellite=json.loads((root/"data/satellite-appearance.json").read_text());ablation="--ablation" in __import__("sys").argv
mountain_ablation="--mountain-ablation" in __import__("sys").argv
prefix="egl-cp014-final-close" if "--close" in __import__("sys").argv else ("egl-cp014-final-geometry-only" if mountain_ablation else ("egl-cp014-final-ablation" if ablation else "egl-cp014-final"))
close="--close" in __import__("sys").argv
wide="--vista-wide" in __import__("sys").argv
vista="--vista" in __import__("sys").argv or wide
if vista:prefix="egl-cp014-final-vista-wide" if wide else "egl-cp014-final-vista"
west_ablation="--west-ablation" in __import__("sys").argv
context_mask="--context-mask" in __import__("sys").argv
moraine="--moraine" in __import__("sys").argv or context_mask
if moraine:prefix="egl-cp014-final-context-mask" if context_mask else "egl-cp014-final-moraine"
if vista and west_ablation:prefix="egl-cp014-final-vista-ablation"
egl=C.CDLL('libEGL.so.1');gl=C.CDLL('libGLESv2.so.2')
P=C.c_void_p;I=C.c_int;U=C.c_uint;F=C.c_float;B=C.c_ubyte
def bind(lib,name,restype,args):
    f=getattr(lib,name);f.restype=restype;f.argtypes=args;return f
eglGetDisplay=bind(egl,'eglGetDisplay',P,[P]);eglInitialize=bind(egl,'eglInitialize',U,[P,C.POINTER(I),C.POINTER(I)])
eglChooseConfig=bind(egl,'eglChooseConfig',U,[P,C.POINTER(I),C.POINTER(P),I,C.POINTER(I)])
eglBindAPI=bind(egl,'eglBindAPI',U,[U]);eglCreatePbufferSurface=bind(egl,'eglCreatePbufferSurface',P,[P,P,C.POINTER(I)])
eglCreateContext=bind(egl,'eglCreateContext',P,[P,P,P,C.POINTER(I)])
eglMakeCurrent=bind(egl,'eglMakeCurrent',U,[P,P,P,P])
compact='--compact' in __import__('sys').argv
prefix='egl-cp016-'+('compact-' if compact else '')+historic_mode
dummy={'width':1,'height':1,'b64':'AAAA'}
W,H=800,450
display=eglGetDisplay(None);major=I();minor=I();assert eglInitialize(display,C.byref(major),C.byref(minor))
assert eglBindAPI(0x30A0)
attrs=(I*17)(0x3033,1,0x3040,0x40,0x3024,8,0x3023,8,0x3022,8,0x3025,24,0x3021,8,0x3026,0,0x3038)
conf=P();cnt=I();assert eglChooseConfig(display,attrs,C.byref(conf),1,C.byref(cnt)) and cnt.value
surf=eglCreatePbufferSurface(display,conf,(I*5)(0x3057,W,0x3056,H,0x3038));ctx=eglCreateContext(display,conf,None,(I*3)(0x3098,3,0x3038));assert surf and ctx
assert eglMakeCurrent(display,surf,surf,ctx)
def g(name,restype,args):return bind(gl,'gl'+name,restype,args)
getstr=g('GetString',C.c_char_p,[U]);print(getstr(0x1F02).decode(),getstr(0x1F01).decode())
createShader=g('CreateShader',U,[U]);shaderSource=g('ShaderSource',None,[U,I,C.POINTER(C.c_char_p),C.POINTER(I)])
compileShader=g('CompileShader',None,[U]);getShaderiv=g('GetShaderiv',None,[U,U,C.POINTER(I)])
shaderLog=g('GetShaderInfoLog',None,[U,I,C.POINTER(I),P])
createProgram=g('CreateProgram',U,[]);attachShader=g('AttachShader',None,[U,U]);linkProgram=g('LinkProgram',None,[U]);getProgramiv=g('GetProgramiv',None,[U,U,C.POINTER(I)]);programLog=g('GetProgramInfoLog',None,[U,I,C.POINTER(I),P])
header='#version 300 es\nprecision highp float;\n'
src=(root/'historic-1984-template.html').read_text()
def shader(k,s):
    sh=createShader(k);p=C.c_char_p((header+s).encode());shaderSource(sh,1,C.byref(p),None);compileShader(sh)
    ok=I();getShaderiv(sh,0x8B81,C.byref(ok))
    if not ok.value:
        b=C.create_string_buffer(8192);shaderLog(sh,len(b),None,b);raise RuntimeError(b.value.decode())
    return sh
def program(name):
    vs,fs=re.search(r'const '+name+r'=prog\(header\+`(.*?)`,header\+`(.*?)`\);',src,re.S).groups()
    if context_mask and name=="terrain":
        fs=fs.replace("color=vec4(clamp(rgb,0.,1.),1.);","color=vec4(GlacierMode>.5?vec3(historicDebris,historicGlacier*(1.-historicDebris),historicIce):clamp(rgb,0.,1.),1.);")
    p=createProgram();attachShader(p,shader(0x8B31,vs));attachShader(p,shader(0x8B30,fs));linkProgram(p)
    ok=I();getProgramiv(p,0x8B82,C.byref(ok))
    if not ok.value:
        b=C.create_string_buffer(8192);programLog(p,len(b),None,b);raise RuntimeError(b.value.decode())
    return p
sky,terrain=program('sky'),program('terrain')
genVAO=g('GenVertexArrays',None,[I,C.POINTER(U)]);bindVAO=g('BindVertexArray',None,[U]);vao=U();genVAO(1,C.byref(vao));bindVAO(vao.value)
genBuf=g('GenBuffers',None,[I,C.POINTER(U)]);bindBuf=g('BindBuffer',None,[U,U]);bufferData=g('BufferData',None,[U,C.c_ssize_t,P,U])
va=g('VertexAttribPointer',None,[U,I,U,B,I,P]);enableVA=g('EnableVertexAttribArray',None,[U])
for target,a in [(0x8892,vb),(0x8893,idx)]:
    b=U();genBuf(1,C.byref(b));bindBuf(target,b.value);bufferData(target,a.nbytes,P(a.ctypes.data),0x88E4)
    if target==0x8892:
        for i,size,offset in [(0,3,0),(1,3,12),(2,1,24),(3,1,28)]:
            enableVA(i);va(i,size,0x1406,0,32,P(offset))
use=g('UseProgram',None,[U]);getuni=g('GetUniformLocation',I,[U,C.c_char_p]);u3=g('Uniform3f',None,[I,F,F,F]);u1=g('Uniform1f',None,[I,F])
genTex=g('GenTextures',None,[I,C.POINTER(U)])
activeTex=g('ActiveTexture',None,[U])
bindTex=g('BindTexture',None,[U,U])
pixelStore=g('PixelStorei',None,[U,I])
texImage=g('TexImage2D',None,[U,I,I,I,I,I,U,U,P])
texParam=g('TexParameteri',None,[U,U,I])
mipmap=g('GenerateMipmap',None,[U])
uInt=g('Uniform1i',None,[I,I]); u2=g('Uniform2f',None,[I,F,F])
for unit,asset in enumerate(('snow_02','rocks_ground_01')):
    m=materials[asset];a=np.frombuffer(base64.b64decode(m['b64']),np.uint8)
    tex=U();genTex(1,C.byref(tex));activeTex(0x84C0+unit);bindTex(0x0DE1,tex.value)
    pixelStore(0x0CF5,1);texImage(0x0DE1,0,0x8051,m['width'],m['height'],0,0x1907,0x1401,P(a.ctypes.data))
    for name,value in [(0x2801,0x2703),(0x2800,0x2601),(0x2802,0x2901),(0x2803,0x2901)]:texParam(0x0DE1,name,value)
    mipmap(0x0DE1)
local=json.loads((root/"data/local-snow.json").read_text())
mountain=json.loads((root/"data/mountain-material.json").read_text())
cliff=json.loads((root/"data/cliff-material.json").read_text())
from spectral_atlas import make_atlas
west=make_atlas(root)
for unit,key in [(3,"mask"),(4,"tint"),(5,"local"),(6,"mountain-mask"),(7,"mountain-tint"),(8,"cliff"),(9,"west-mask"),(10,"west-tint"),(11,"west-shadow")]:
    m=west[key.split("-")[1]] if key.startswith("west-") else cliff if key=="cliff" else local if key=="local" else mountain[key.split("-")[1]] if key.startswith("mountain-") else satellite[key];m=dummy if compact else m;a=np.frombuffer(base64.b64decode(m["b64"]),np.uint8)
    tex=U();genTex(1,C.byref(tex));activeTex(0x84C0+unit);bindTex(0x0DE1,tex.value)
    pixelStore(0x0CF5,1);texImage(0x0DE1,0,0x8051,m["width"],m["height"],0,0x1907,0x1401,P(a.ctypes.data))
    for name,value in [(0x2801,0x2703),(0x2800,0x2601),(0x2802,0x2901 if key=="cliff" else 0x812F),(0x2803,0x2901 if key=="cliff" else 0x812F)]:texParam(0x0DE1,name,value)
    mipmap(0x0DE1)
grit=json.loads((root/'data/grit-material.json').read_text())
for unit,key in [(12,'color'),(13,'normal'),(14,'aux')]:
    m=dummy if compact else grit[key];a=np.frombuffer(base64.b64decode(m['b64']),np.uint8)
    tex=U();genTex(1,C.byref(tex));activeTex(0x84C0+unit);bindTex(0x0DE1,tex.value)
    pixelStore(0x0CF5,1);texImage(0x0DE1,0,0x8051,m['width'],m['height'],0,0x1907,0x1401,P(a.ctypes.data))
    for name,value in [(0x2801,0x2703),(0x2800,0x2601),(0x2802,0x2901),(0x2803,0x2901)]:texParam(0x0DE1,name,value)
    mipmap(0x0DE1)
context=dummy if compact else json.loads((root/'data/glacier-context-material.json').read_text());a=np.frombuffer(base64.b64decode(context['b64']),np.uint8)
tex=U();genTex(1,C.byref(tex));activeTex(0x84C0+15);bindTex(0x0DE1,tex.value)
pixelStore(0x0CF5,1);texImage(0x0DE1,0,0x8051,context['width'],context['height'],0,0x1907,0x1401,P(a.ctypes.data))
for name,value in [(0x2801,0x2703),(0x2800,0x2601),(0x2802,0x812F),(0x2803,0x812F)]:texParam(0x0DE1,name,value)
mipmap(0x0DE1)
shadow=np.frombuffer(gzip.decompress(base64.b64decode(json.loads((root/'data/historic-contact-shadow.json').read_text())['b64_gzip'])),dtype=np.uint8);n=camera['shadowN'];assert shadow.size==n*n*camera.get('patchCount',3)*2
tex=U();genTex(1,C.byref(tex));activeTex(0x84C2);bindTex(0x0DE1,tex.value);pixelStore(0x0CF5,1);texImage(0x0DE1,0,0x822B,n,n*camera.get('patchCount',3),0,0x8227,0x1401,P(shadow.ctypes.data))
for name,value in [(0x2801,0x2601),(0x2800,0x2601),(0x2802,0x812F),(0x2803,0x812F)]:texParam(0x0DE1,name,value)
getError=g('GetError',U,[]);viewport=g('Viewport',None,[I,I,I,I]);clearColor=g('ClearColor',None,[F,F,F,F]);clear=g('Clear',None,[U]);enable=g('Enable',None,[U]);disable=g('Disable',None,[U]);drawArr=g('DrawArrays',None,[U,I,I]);drawEl=g('DrawElements',None,[U,I,U,P]);readPix=g('ReadPixels',None,[I,I,I,I,U,U,P]);finish=g('Finish',None,[])
tx,tz=camera['target']
reports=[]
for j,view in enumerate(camera['historic']):
    px,pz,eye=view['x'],view['z'],view['eye']
    if True:yaw=view["yaw"];pitch=view["pitch"]
    else:yaw=math.atan2(tx-px,-(tz-pz));pitch=math.atan2(view['targetY']-(eye-1.65),math.hypot(tx-px,tz-pz))*.76
    if close:pitch=-.38
    forward=norm([math.sin(yaw)*math.cos(pitch),math.sin(pitch),-math.cos(yaw)*math.cos(pitch)]);right=norm(np.cross(forward,[0,1,0]));up=np.cross(right,forward)
    if vista:
        roll=0 if wide else view["roll"];right,up=right*math.cos(roll)+up*math.sin(roll),up*math.cos(roll)-right*math.sin(roll)
    viewport(0,0,W,H);clearColor(.1,.2,.3,1.);clear(0x4000|0x100)
    for program_,env in [(sky,False),(terrain,True)]:
        use(program_)
        if env:enable(0x0B71)
        else:disable(0x0B71)
        light=west['sun_east_up_south'] if vista and not west_ablation else sun
        for name,vec in {'F':forward,'R':right,'U':up,'S':light,'E':(px,eye,pz)}.items():
            loc=getuni(program_,name.encode())
            if loc>=0:u3(loc,*vec)
        u1(getuni(program_,b'VistaMode'),1 if vista and not west_ablation else 0);u1(getuni(program_,b'GlacierMode'),1 if moraine else 0);u1(getuni(program_,b'A'),W/H);u1(getuni(program_,b'T'),math.tan(math.pi*(view["vfov"])/360))
        if env:
            uInt(getuni(program_,b'SnowTex'),0);uInt(getuni(program_,b'RockTex'),1);uInt(getuni(program_,b'ContactTex'),2);uInt(getuni(program_,b'SatelliteMask'),3);uInt(getuni(program_,b'SatelliteTint'),4);uInt(getuni(program_,b'LocalSnow'),5);uInt(getuni(program_,b'MountainMask'),6);uInt(getuni(program_,b'MountainTint'),7);uInt(getuni(program_,b'CliffTex'),8);uInt(getuni(program_,b'WestMask'),9);uInt(getuni(program_,b'WestTint'),10);uInt(getuni(program_,b'WestShadow'),11);uInt(getuni(program_,b'GritColor'),12);uInt(getuni(program_,b'GritNormal'),13);uInt(getuni(program_,b'GritAux'),14);uInt(getuni(program_,b'GlacierContext'),15);u1(getuni(program_,b'CliffMedian'),cliff['median_luminance']);u1(getuni(program_,b'MountainStrength'),0);u1(getuni(program_,b'SourceStrength'),0)
            for i,point in enumerate(camera['points']):u2(getuni(program_,f'Patch{i}'.encode()),*point)
            u1(getuni(program_,b'PatchRadius'),camera['patchRadius'])
            u2(getuni(program_,b'MatMedian'),materials['snow_02']['median_luminance'],materials['rocks_ground_01']['median_luminance'])
            drawEl(4,idx.size,0x1405,None)
        else:drawArr(4,0,3)
    finish();pix=np.empty((H,W,4),dtype=np.uint8);readPix(0,0,W,H,0x1908,0x1401,P(pix.ctypes.data));assert getError()==0
    rgb=np.flipud(pix[:,:,:3]);assert context_mask or np.std(rgb)>10
    Image.fromarray(rgb).save(root/f'{prefix}-view-{j+1}.png')
    reports.append({'view':j+1,'cameraHeight_m':1.65,'width':W,'height':H,'stdRGB':float(np.std(rgb)),'glError':0,'horizontalTranslation_m':view.get('translated_m',0)})
report={'renderer':getstr(0x1F01).decode(),'OpenGLES':getstr(0x1F02).decode(),'shaderCompilation':'both programs compile and link','triangles':idx.size//3,'actualRenders':reports,'scope':('Actual native diagnostic material mask output on exact selected geometry; intentionally false color, not physical render.' if context_mask else 'Native EGL GLES3 separate historic terrain proof using actual source mesh and previous generic physical GLSL; not selected browser runtime or actual conditions.')}
(root/f'{prefix}-report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
