#!/usr/bin/env python3
"""Offscreen EGL/GLES3 validation of the browser GLSL, without a browser.
Generated actual terrain view, not a reference photograph or browser screenshot.
"""
import os
os.environ.setdefault('LIBGL_ALWAYS_SOFTWARE','1')
os.environ.setdefault('EGL_PLATFORM','surfaceless')
os.environ.setdefault('LP_NUM_THREADS','2')
import ctypes as C,math,json,re,base64
from pathlib import Path
import numpy as np
from PIL import Image
root=Path(__file__).parent
d=json.loads((root/'data/terrain.json').read_text())
n=d['width'];step=d['step_m'];half=(n-1)/2*step;h=np.frombuffer(base64.b64decode(d['heights_b64']),'<i2').reshape(n,n).astype(np.float32)-5000
def norm(x):
    a=np.array(x,dtype=np.float64);return a/np.maximum(np.linalg.norm(a,axis=-1,keepdims=True),1e-9)
def samp(x,z):
    u=np.clip((np.asarray(x)+half)/step,0,n-1);v=np.clip((np.asarray(z)+half)/step,0,n-1)
    i=np.minimum(np.floor(u).astype(int),n-2);j=np.minimum(np.floor(v).astype(int),n-2)
    f=u-i;g=v-j
    return (h[j,i]*(1-f)+h[j,i+1]*f)*(1-g)+(h[j+1,i]*(1-f)+h[j+1,i+1]*f)*g
z,x=np.meshgrid(np.arange(n)*step-half,np.arange(n)*step-half,indexing='ij')
dz,dx=np.gradient(h,step);normal=norm(np.stack([-dx,np.ones_like(dx),-dz],axis=-1))
sun=norm([.76,.69,-.42]);horizontal=norm([sun[0],0,sun[2]]);tans=sun[1]/np.hypot(sun[0],sun[2])
hor=np.full_like(h,-10.)
for t in np.arange(step,6500,step):
    px=x+horizontal[0]*t;pz=z+horizontal[2]*t
    valid=(np.abs(px)<=half)&(np.abs(pz)<=half)
    hor=np.maximum(hor,np.where(valid,(samp(px,pz)-h-5)/t,-10))
shade=np.clip((tans-hor+.02)/.045,0,1)
vb=np.ascontiguousarray(np.concatenate([x[...,None],h[...,None],z[...,None],normal,shade[...,None]],axis=-1),dtype=np.float32)
i=np.arange(n*n,dtype=np.uint32).reshape(n,n)[:-1,:-1]
idx=np.ascontiguousarray(np.stack([i,i+n,i+1,i+1,i+n,i+n+1],axis=-1).reshape(-1),dtype=np.uint32)
egl=C.CDLL('libEGL.so.1');gl=C.CDLL('libGLESv2.so.2')
P=C.c_void_p;I=C.c_int;U=C.c_uint;F=C.c_float;B=C.c_ubyte
def bind(lib,name,restype,args):
    f=getattr(lib,name);f.restype=restype;f.argtypes=args;return f
eglGetDisplay=bind(egl,'eglGetDisplay',P,[P]);eglInitialize=bind(egl,'eglInitialize',U,[P,C.POINTER(I),C.POINTER(I)])
eglChooseConfig=bind(egl,'eglChooseConfig',U,[P,C.POINTER(I),C.POINTER(P),I,C.POINTER(I)])
eglBindAPI=bind(egl,'eglBindAPI',U,[U]);eglCreatePbufferSurface=bind(egl,'eglCreatePbufferSurface',P,[P,P,C.POINTER(I)])
eglCreateContext=bind(egl,'eglCreateContext',P,[P,P,P,C.POINTER(I)])
eglMakeCurrent=bind(egl,'eglMakeCurrent',U,[P,P,P,P])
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
src=(root/'index-template.html').read_text()
def shader(k,s):
    sh=createShader(k);p=C.c_char_p((header+s).encode());shaderSource(sh,1,C.byref(p),None);compileShader(sh)
    ok=I();getShaderiv(sh,0x8B81,C.byref(ok))
    if not ok.value:
        b=C.create_string_buffer(8192);shaderLog(sh,len(b),None,b);raise RuntimeError(b.value.decode())
    return sh
def program(name):
    vs,fs=re.search(r'const '+name+r'=prog\(header\+`(.*?)`,header\+`(.*?)`\);',src,re.S).groups()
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
        for i,size,offset in [(0,3,0),(1,3,12),(2,1,24)]:
            enableVA(i);va(i,size,0x1406,0,28,P(offset))
use=g('UseProgram',None,[U]);getuni=g('GetUniformLocation',I,[U,C.c_char_p]);u3=g('Uniform3f',None,[I,F,F,F]);u1=g('Uniform1f',None,[I,F])
getError=g('GetError',U,[]);viewport=g('Viewport',None,[I,I,I,I]);clearColor=g('ClearColor',None,[F,F,F,F]);clear=g('Clear',None,[U]);enable=g('Enable',None,[U]);disable=g('Disable',None,[U]);drawArr=g('DrawArrays',None,[U,I,I]);drawEl=g('DrawElements',None,[U,I,U,P]);readPix=g('ReadPixels',None,[I,I,I,I,U,U,P]);finish=g('Finish',None,[])
peakr,peakc=np.unravel_index(h.argmax(),h.shape);tx=peakc*step-half;tz=peakr*step-half
reports=[]
for j,(r,c) in enumerate([(178,174),(44,134),(100,56)]):
    px=c*step-half;pz=r*step-half;eye=samp(px,pz)+1.65
    yaw=math.atan2(tx-px,-(tz-pz));pitch=math.atan2(samp(tx,tz)-samp(px,pz),math.hypot(tx-px,tz-pz))*.76
    forward=norm([math.sin(yaw)*math.cos(pitch),math.sin(pitch),-math.cos(yaw)*math.cos(pitch)]);right=norm(np.cross(forward,[0,1,0]));up=np.cross(right,forward)
    viewport(0,0,W,H);clearColor(.1,.2,.3,1.);clear(0x4000|0x100)
    for program_,env in [(sky,False),(terrain,True)]:
        use(program_)
        if env:enable(0x0B71)
        else:disable(0x0B71)
        for name,vec in {'F':forward,'R':right,'U':up,'S':sun,'E':(px,eye,pz)}.items():
            loc=getuni(program_,name.encode())
            if loc>=0:u3(loc,*vec)
        u1(getuni(program_,b'A'),W/H);u1(getuni(program_,b'T'),math.tan(math.pi*50/360))
        if env:drawEl(4,idx.size,0x1405,None)
        else:drawArr(4,0,3)
    finish();pix=np.empty((H,W,4),dtype=np.uint8);readPix(0,0,W,H,0x1908,0x1401,P(pix.ctypes.data));assert getError()==0
    rgb=np.flipud(pix[:,:,:3]);assert np.std(rgb)>10
    Image.fromarray(rgb).save(root/f'egl-view-{j+1}.jpg',quality=92)
    reports.append({'view':j+1,'cameraHeight_m':float(eye-samp(px,pz)),'width':W,'height':H,'stdRGB':float(np.std(rgb)),'glError':0})
report={'renderer':getstr(0x1F01).decode(),'OpenGLES':getstr(0x1F02).decode(),'shaderCompilation':'both programs compile and link','triangles':idx.size//3,'actualRenders':reports,'scope':'Native EGL GLES3 validation using exact browser GLSL and reconstructed same data/cameras; not browser interaction or hardware performance verification'}
(root/'egl-report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
