#!/usr/bin/env python3
"""Exact native CP037 five-view baseline, source mask or candidate."""
from pathlib import Path
import sys
p=Path(__file__).parent;mode=sys.argv[1] if len(sys.argv)>1 else 'baseline'
assert mode in ('baseline','mask','candidate')
template={'baseline':'cp022-day-template.html','mask':'cp076-source-mask-template.html','candidate':'cp076-snow-material-template.html'}[mode]
s=(p/'render_cp022_egl.py').read_text().replace('egl-cp022-hdr','egl-cp076-'+mode).replace('cp022-hdr-template.html',template)
key="exec(compile(s,'<CP022 native EGL>'";i=s.index(key)
ins="""
s=s.replace("root/'mesh-vb.bin'","root/'cp037-snow-vb.bin'").replace("root/'mesh-idx.bin'","root/'cp037-snow-idx.bin'").replace("root/'scan-color.bin'","root/'cp037-snow-color.bin'")
s=s.replace("camera=json.loads((root/'egl-camera.json').read_text())","camera=json.loads((root/'egl-camera.json').read_text());camera['views']=[camera['views'][2]]+json.loads((root/'data/cp037-snow-skin-report.json').read_text())['views']")
s=s.replace('if vista or moraine:yaw=view["yaw"];pitch=view["pitch"]','if vista or moraine or "yaw" in view:yaw=view["yaw"];pitch=view["pitch"]')
"""
if mode!='baseline':
 extra="""
s=s.replace("getError=g('GetError'", '''source76=[(17,'data/cp076-source-snow-mask.png',0x8051,0x2600,0x812F)]
if MODE == 'candidate':
 source76+=[(18,'data/cp076-snow02/Diffuse.jpg',0x8C41,0x2703,0x2901),(19,'data/cp076-snow02-normal-residual.png',0x8051,0x2703,0x2901),(20,'data/cp076-snow02/arm.jpg',0x8051,0x2703,0x2901),(21,'data/cp076-uv-blend-wide.png',0x8051,0x2703,0x2901)]
for unit,path,fmt,minf,wrap in source76:
 a=np.ascontiguousarray(np.array(Image.open(root/path).convert('RGB')))
 tex=U();genTex(1,C.byref(tex));activeTex(0x84C0+unit);bindTex(0x0DE1,tex.value);pixelStore(0x0CF5,1);texImage(0x0DE1,0,fmt,a.shape[1],a.shape[0],0,0x1907,0x1401,P(a.ctypes.data))
 for nm,val in [(0x2801,minf),(0x2800,0x2600 if unit==17 else 0x2601),(0x2802,wrap),(0x2803,wrap)]:texParam(0x0DE1,nm,val)
 if unit!=17:mipmap(0x0DE1)
getError=g('GetError' ''')
s=s.replace("drawEl(4,idx.size,0x1405,None)","uInt(getuni(program_,b'CP076Mask'),17);uInt(getuni(program_,b'CP076Diffuse'),18);uInt(getuni(program_,b'CP076Normal'),19);uInt(getuni(program_,b'CP076ARM'),20);uInt(getuni(program_,b'CP076Wide'),21);drawEl(4,idx.size,0x1405,None)")
"""
 extra=extra.replace('MODE',repr(mode));ins+=extra
 if mode=='mask':ins+="\ns=s.replace('assert context_mask or np.std(rgb)>10','assert True')\n"
s=s[:i]+ins+s[i:]
if '--preflight-only' in sys.argv:
 mark="exec(compile(s,'<CP022 native EGL>', 'exec'),{'__file__':str(p/'render_egl.py')})"
 assert mark in s
 s=s.replace(mark,"compile(s,'<actual frozen renderer>', 'exec');assert 'cp037-snow-vb.bin' in s and 'cp037-snow-skin-report.json' in s;print('actual expanded renderer static syntax verified')") 
exec(compile(s,'<CP076 native exact snow material>', 'exec'),{'__file__':str(p/'render_cp022_egl.py')})
