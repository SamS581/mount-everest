#!/usr/bin/env python3
"""Exact CP038 prior, actual old/new affected triangle masks, or CP079
candidate. Native EGL only; no browser or local weather/access claim.
No candidate until prior parity and visibility gate independently pass."""
from pathlib import Path
import sys
p=Path(__file__).parent
mode=sys.argv[1];assert mode in ('prior','old-mask','new-mask','candidate')
base=(p/'render_cp038_mixed_candidate.py').read_text().replace('egl-cp038-candidate','egl-cp079-'+mode)
if mode in ('new-mask','candidate'):
 base=base.replace('cp038-mixed-vb.bin','cp079-scree-vb.bin').replace('cp038-mixed-idx.bin','cp079-scree-idx.bin').replace('cp038-mixed-color.bin','cp079-scree-color.bin')
if mode in ('old-mask','new-mask'):
 # Only diagnostic: regroup exact original triangles into unaffected and
 # affected draws. Both use exact same geometry/vertex/depth as physical
 # rendering. All original exterior geometry still occludes correctly.
 target='sky,terrain=program(\'sky\'),program(\'terrain\')'
 add="""src=src.replace('void main(){vec3 ray=normalize(', 'void main(){color=vec4(0.,0.,0.,1.);return;vec3 ray=normalize(')
src=src.replace('uniform sampler2D CP038Mask;', 'uniform float CP079Flag;uniform sampler2D CP038Mask;')
src=src.replace('void main(){\n  vec3 N=normalize(nrm);','void main(){color=vec4(CP079Flag,0.,0.,1.);return;\n  vec3 N=normalize(nrm);')
""".replace('void main(){\n','void main(){\\n').replace('return;\n  vec3','return;\\n  vec3')
 # Affected faces are exact actual build output IDs, not a screen region.
 pre="""affected=np.load(root/'cp079-OLDNEW-affected-faces.npy')
ntri=idx.size//3;assert affected.ndim==1 and len(affected)>0 and affected.min()>=0 and affected.max()<ntri
old_idx=idx.reshape(-1,3);mark=np.ones(ntri,bool);mark[affected]=False
unaffected_count=int(mark.sum())*3
idx=np.concatenate((old_idx[mark],old_idx[affected])).ravel()
assert idx.size==ntri*3
""".replace('OLDNEW','old' if mode=='old-mask' else 'new')
 draw="u1(getuni(program_,b'CP079Flag'),0.);drawEl(4,unaffected_count,0x1405,None);u1(getuni(program_,b'CP079Flag'),1.);drawEl(4,idx.size-unaffected_count,0x1405,P(unaffected_count*4))"
 # Nested wrapper source assembly mechanically compile-checked prior to
 # actual EGL. Preserve old draw ordering and shader except mask mode.
 nested="s=s.replace("+repr(target)+","+repr(add+target)+")\n"
 nested+="s=s.replace("+repr("camera=json.loads((root/'egl-camera.json').read_text())")+","+repr(pre+"camera=json.loads((root/'egl-camera.json').read_text())")+")\n"
 nested+="s=s.replace("+repr("drawEl(4,idx.size,0x1405,None)")+","+repr(draw)+")\n"
 nested+="s=s.replace('assert context_mask or np.std(rgb)>10','assert np.all((rgb==0)|(rgb==255)) and np.all(rgb[:,:,1:]==0)')\n"
 sentinel="'''+s[i:]";assert base.count(sentinel)==1
 base=base.replace(sentinel,nested.replace('\\','\\\\')+sentinel)
exec(compile(base,'<CP079 frozen actual>', 'exec'),{'__file__':str(p/'render_cp038_mixed_candidate.py')})
