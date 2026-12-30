#!/usr/bin/env python3
from pathlib import Path
p=Path(__file__).parent;s=(p/'render_cp016_historic.py').read_text()
s=s.replace("root/f'cp016-{historic_mode}-vb.bin'","root/'cp030-adaptive-vb.bin'").replace("root/f'cp016-{historic_mode}-idx.bin'","root/'cp030-adaptive-idx.bin'").replace("root/f'cp016-{historic_mode}-camera.json'","root/'cp030-adaptive-camera.json'")
s=s.replace("prefix='egl-cp016-'+('compact-' if compact else '')+historic_mode","prefix='egl-cp030-historic-material'").replace("root/'historic-1984-template.html'","root/'cp030-historic-material-template.html'")
s=s.replace("m=dummy if compact else m;a=np.frombuffer","m=(json.loads((root/'data/cp030-material-context.json').read_text()) if key=='mask' else cliff if key=='cliff' else dummy);a=np.frombuffer")
s=s.replace("m=dummy if compact else grit[key]","m=grit[key]")
exec(compile(s,'<CP030 whole historic material>', 'exec'),{'__file__':str(p/'render_cp016_historic.py')})
