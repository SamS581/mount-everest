#!/usr/bin/env python3
"""Native EGL only frozen high-model six actual matched/translated views.
Baseline exact CP050 shading on CP051 geometry; candidate generic low sun.
No browser or historical/site weather/current conditions claim."""
from pathlib import Path
import sys
p=Path(__file__).parent
mode=sys.argv[1] if len(sys.argv)>1 else 'baseline'
assert mode in ('baseline','candidate')
s=(p/'render_cp042_qa.py').read_text().replace('cp041-curved-template.html','cp050-horizon-template.html' if mode=='baseline' else 'cp065-low-sun-template.html')
s=s.replace("mode=sys.argv[1] if len(sys.argv)>1 else 'baseline'","mode='baseline'").replace("f'egl-cp042-{mode}'",repr('egl-cp065-'+mode))
for k in ['vb','idx','color']:s=s.replace(f'cp041-curved-{k}.bin',f'cp051-multisector-{k}.bin')
a="VV=json.loads((root/'data/cp040-peak-native-views.json').read_text())['highest_views'];camera['views']=[VV[i] for i in ([0,8,4,9] if '--all-high' not in __import__('sys').argv else range(len(VV)))]"
b="VV=json.loads((root/'data/cp040-peak-native-views.json').read_text())['highest_views'];camera['views']=[VV[i] for i in [0,2,4,6,8,9]]"
assert a in s;s=s.replace(a,b)
if mode=='candidate':
 marker='getError=g(\'GetError\'""")';assert marker in s
 # Existing actual wrapper touches s (render_egl) inside quoted string. Add
 # source table and exact directional maps before actual program rendering.
 s=s.replace(marker,"""cp65=json.loads((root/'data/cp064-analytic-sky.json').read_text())
A65=np.concatenate([np.frombuffer(base64.b64decode(x['sky_f16_b64']),dtype='<f2').reshape(64,128,3) for x in cp65['levels']],axis=0)
assert A65.shape==(192,128,3)
for unit,name in [(18,'near'),(19,'far')]:
 spec=json.loads((root/f'data/cp064-{name}-depth-report.json').read_text())
 path=root/f'data/cp064-{name}-sun-depth.png'
 import hashlib
 assert hashlib.file_digest(path.open('rb'),'sha256').hexdigest()==spec['png_sha256']
 a65=np.ascontiguousarray(np.array(Image.open(path).convert('RGB')))
 tex=U();genTex(1,C.byref(tex));activeTex(0x84C0+unit);bindTex(0x0DE1,tex.value);pixelStore(0x0CF5,1);texImage(0x0DE1,0,0x8051,a65.shape[1],a65.shape[0],0,0x1907,0x1401,P(a65.ctypes.data))
 for param,value in [(0x2801,0x2600),(0x2800,0x2600),(0x2802,0x812F),(0x2803,0x812F)]:texParam(0x0DE1,param,value)
tex=U();genTex(1,C.byref(tex));activeTex(0x84C0+20);bindTex(0x0DE1,tex.value);pixelStore(0x0CF5,1);texImage(0x0DE1,0,0x881B,128,192,0,0x1907,0x140B,P(A65.ctypes.data))
for param,value in [(0x2801,0x2601),(0x2800,0x2601),(0x2802,0x2901),(0x2803,0x812F)]:texParam(0x0DE1,param,value)
sun=np.array(cp65['solar_direction'],dtype=np.float64)
"""+marker)
 s=s.replace("uInt(getuni(program_,b'HdrSky'),16);drawEl","uInt(getuni(program_,b'HdrSky'),16);uInt(getuni(program_,b'CP065DepthNear'),18);uInt(getuni(program_,b'CP065DepthFar'),19);uInt(getuni(program_,b'CP065Sky'),20);drawEl")
 # Sky call is implemented in the nested CP022 wrapper. Bind the physical
 # source sampler on both programs in common use(program_) path.
 target="s=s.replace('drawEl(4,idx.size,0x1405,None)'";assert target in s
 s=s.replace(target,"s=s.replace('use(program_)',\"use(program_);uInt(getuni(program_,b'CP065Sky'),20)\")\n"+target)
exec(compile(s,'<CP065 frozen native actual low-sun trial>', 'exec'),{'__file__':str(p/'render_cp042_qa.py')})
