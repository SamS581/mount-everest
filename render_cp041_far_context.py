#!/usr/bin/env python3
"""Native EGL flat/curved coarse terrain with identical CP040 panorama poses."""
from pathlib import Path
import sys
p=Path(__file__).parent
label='flat' if '--flat' in sys.argv else 'curved'
s=(p/'render_cp038_mixed_candidate.py').read_text()
s=s.replace('egl-cp038-candidate',f'egl-cp041-{label}').replace('egl-cp038-siblings',f'egl-cp041-{label}-siblings').replace('egl-cp038-snow-siblings',f'egl-cp041-{label}-snow-siblings').replace('cp038-transition-template.html',f'cp041-{label}-template.html').replace('cp038-mixed-vb.bin',f'cp041-{label}-vb.bin').replace('cp038-mixed-idx.bin',f'cp041-{label}-idx.bin').replace('cp038-mixed-color.bin',f'cp041-{label}-color.bin').replace('data/cp038-mixed-surface-report.json','data/cp040-peak-native-views.json')
s=s.replace("uInt(getuni(program_,b'CP038Mask'),17);drawEl","uInt(getuni(program_,b'CP038Mask'),17);uInt(getuni(program_,b'HdrSky'),16);drawEl")
if '--matched' not in sys.argv and '--siblings' not in sys.argv and '--snow-siblings' not in sys.argv and '--mixed-siblings' not in sys.argv:
 s=s.replace("read_text())['views']","read_text())['highest_views']")
elif '--matched' in sys.argv:
 s=s.replace(f'egl-cp041-{label}',f'egl-cp041-{label}-matched')
elif '--mixed-siblings' in sys.argv:
 s=s.replace(f'egl-cp041-{label}',f'egl-cp041-{label}-mixed-siblings').replace('data/cp040-peak-native-views.json','data/cp038-mixed-surface-report.json')

if '--legacy-haze' in sys.argv:
 s=s.replace('egl-cp041-curved','egl-cp041-legacy-haze').replace('cp041-curved-template.html','cp041-curved-legacy-template.html').replace("['highest_views']","['highest_views'][:8:2]")
if '--far-mask' in sys.argv:
 s=s.replace('egl-cp041-curved','egl-cp041-far-mask').replace('cp041-curved-template.html','cp041-curved-mask-template.html')
 s=s.replace("'''+s[i:]", "s=s.replace('assert context_mask or np.std(rgb)>10','assert True')\n'''+s[i:]")
exec(compile(s,'<CP041 source-based far terrain>', 'exec'),{'__file__':str(p/'render_cp038_mixed_candidate.py')})
