#!/usr/bin/env python3
"""Native EGL orthographic directional depth of exact CP051 geometry.
Generic sunlight only, no measured weather/conditions. Reconstructed after
cloud reset; exact prior map hash is compared, not assumed."""
import hashlib,ctypes as C,os,json
import numpy as np
from PIL import Image
os.environ.setdefault("LIBGL_ALWAYS_SOFTWARE","1");os.environ.setdefault("EGL_PLATFORM","surfaceless");os.environ.setdefault("LP_NUM_THREADS","2")
from pathlib import Path
p=Path(__file__).parent
src=(p/'render_egl.py').read_text()
# Reuse exact tested native EGL bindings, not material/render code.
a=src.index('egl=C.CDLL'); b=src.index('def program(name):')
init=src[a:b].replace('W,H=(800,565) if vista and not wide else (800,450)','W,H=(3072,3072)')
init=init.replace("src=(root/'index-template.html').read_text()","")
exec(init,globals());header+='precision highp int;\n'
root=p
S=np.array([.22638590955013188,.6904899025715255,.687002994465035])
R=np.cross([0,1,0],S);R/=np.linalg.norm(R);Uvec=np.cross(S,R)
BAS=np.stack((R,Uvec,S),axis=1)
L=22000.;D=350000.
expected={'vb':'1427548c8644ee204a3a8b74fba6589964e5b681415a09990c6f30593993d5ff','idx':'9a626c475f7d6e8077c96c53c9a033e7eb3e2e0290aaf84019cf215017cc3013','color':'15db229c9ecec786d1ac45a5c81cfc0a7de495541ae5d6b352984025f43aa764'}
def sha(f):return hashlib.file_digest(open(f,'rb'),'sha256').hexdigest()
for k,h in expected.items():assert sha(p/f'cp051-multisector-{k}.bin')==h
vb=np.memmap(p/'cp051-multisector-vb.bin',dtype='<f4',mode='r').reshape(-1,8)
f=np.memmap(p/'cp051-multisector-idx.bin',dtype='<u4',mode='r').reshape(-1,3)
xyz=np.ascontiguousarray(vb[:,:3]@BAS,dtype=np.float32)
parts=[]
for start in range(0,len(f),250000):
 t=f[start:start+250000];q=xyz[t,:2]
 include=(q.min(1)<L).all(1)&(q.max(1)>-L).all(1)
 parts.append(t[include])
idx=np.ascontiguousarray(np.concatenate(parts),dtype=np.uint32);del parts
vs='''layout(location=0) in vec3 P;out highp float q;
void main(){q=P.z;gl_Position=vec4(P.xy/22000.,-q/350000.,1.);}'''
fs='''in highp float q;out vec4 color;
void main(){uint v=uint(floor((q+350000.)*16.+.5));
color=vec4(float((v>>16u)&255u),float((v>>8u)&255u),float(v&255u),255.)/255.;}'''
pr=createProgram();attachShader(pr,shader(0x8B31,vs));attachShader(pr,shader(0x8B30,fs));linkProgram(pr)
ok=I();getProgramiv(pr,0x8B82,C.byref(ok));assert ok.value
genVAO=g('GenVertexArrays',None,[I,C.POINTER(U)]);bindVAO=g('BindVertexArray',None,[U]);vao=U();genVAO(1,C.byref(vao));bindVAO(vao.value)
genBuf=g('GenBuffers',None,[I,C.POINTER(U)]);bindBuf=g('BindBuffer',None,[U,U]);bufferData=g('BufferData',None,[U,C.c_ssize_t,P,U])
for target,A in [(0x8892,xyz),(0x8893,idx)]:
 b=U();genBuf(1,C.byref(b));bindBuf(target,b.value);bufferData(target,A.nbytes,P(A.ctypes.data),0x88E4)
va=g('VertexAttribPointer',None,[U,I,U,B,I,P]);enableVA=g('EnableVertexAttribArray',None,[U]);enableVA(0);va(0,3,0x1406,0,12,None)
g('Viewport',None,[I,I,I,I])(0,0,W,H);g('Disable',None,[U])(0x0BD0);g('Enable',None,[U])(0x0B71)
g('ClearColor',None,[F,F,F,F])(0,0,0,1);g('Clear',None,[U])(0x4100);g('UseProgram',None,[U])(pr)
g('DrawElements',None,[U,I,U,P])(4,idx.size,0x1405,None)
rgba=np.empty((H,W,4),np.uint8)
g('ReadPixels',None,[I,I,I,I,U,U,P])(0,0,W,H,0x1908,0x1401,P(rgba.ctypes.data))
assert g('GetError',U,[])()==0
rgb=np.ascontiguousarray(rgba[:,:,:3]);path=root/'data/cp052-sun-depth.png';Image.fromarray(rgb).save(path)
rep=dict(scope='Exact CP051 geometry generic sun orthographic depth; rebuilt after reset, no historical weather/source measurement',map_size=[W,H],sun_direction=S.tolist(),basis_R=R.tolist(),basis_U=Uvec.tolist(),half_extent_sun_plane_m=L,texel_m=2*L/W,depth_clip_half_m=D,encoding_origin_m=350000,encoding_steps_per_m=16,native_actual_renderer=getstr(0x1F01).decode(),input_mesh_hashes=expected,input_triangles=len(f),projected_overlap_triangles=len(idx),valid_depth_pixels=int(np.any(rgb,axis=2).sum()),png_sha256=sha(path),raw_rgb_sha256=hashlib.sha256(rgb).hexdigest(),row_orientation='original GL bottom row first; upload unchanged',prior_observed_raw_rgb_sha256='69e01a96487eef60b78091de53772e1159ed67c80f5b825ab60be622e0468698')
(root/'data/cp052-depth-report.json').write_text(json.dumps(rep,indent=2));print(json.dumps(rep,indent=2))
