#!/usr/bin/env python3
"""Fixed CP038 actual prior, mask, or candidate on native EGL, not browser."""
from pathlib import Path
import sys
p=Path(__file__).parent
mode=sys.argv[1];assert mode in ('prior','mask','candidate')
base=(p/'render_cp038_mixed_candidate.py').read_text()
base=base.replace('egl-cp038-candidate','egl-cp078-'+mode)
if mode!='prior':
 base=base.replace('cp038-mixed-vb.bin','cp078-'+('mask' if mode=='mask' else 'shadow')+'-vb.bin')
 base=base.replace('cp038-mixed-idx.bin','cp078-contact-idx.bin').replace('cp038-mixed-color.bin','cp078-contact-color.bin')
if mode=='mask':
 # Add exact shader override into the inherited nested wrapper's text
 # before the actual EGL renderer is compiled. All geometry/depth identical.
 target="sky,terrain=program('sky'),program('terrain')"
 add="""src=src.replace('void main(){vec3 ray=normalize(', 'void main(){color=vec4(0.,0.,0.,1.);return;vec3 ray=normalize(')
src=src.replace('void main(){\n  vec3 N=normalize(nrm);','void main(){color=vec4(abs(kind-1.079)<.0001?1.:0.,kind<0.?1.:0.,0.,1.);return;\n  vec3 N=normalize(nrm);')
""".replace('void main(){\n','void main(){\\n').replace('return;\n  vec3','return;\\n  vec3')
 # Two nested Python source levels: use repr twice for the actual
 # inserted renderer text, preserving escapes and original GLSL newlines.
 # Never run any preflight render; compile wrappers only for syntax.
 nested="s=s.replace("+repr(target)+","+repr(add+target)+")\n"+ "s=s.replace('assert context_mask or np.std(rgb)>10','assert np.all((rgb==0)|(rgb==255)) and np.all(rgb[:,:,2]==0)')\n"
 sentinel="'''+s[i:]"
 assert base.count(sentinel)==1
 base=base.replace(sentinel,nested.replace('\\','\\\\')+sentinel)
exec(compile(base,'<CP078 frozen actual>', 'exec'),{'__file__':str(p/'render_cp038_mixed_candidate.py')})
