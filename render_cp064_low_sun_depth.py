#!/usr/bin/env /usr/bin/python3
"""Generic low-sun exact predecessor native directional depth. Separate near
and coarse far map runs; no local weather or measured conditions."""
from pathlib import Path
import sys
p=Path(__file__).parent
mode=sys.argv[1] if len(sys.argv)>1 else 'near'
assert mode in ('near','far')
extent=22000 if mode=='near' else 165000
size=3072 if mode=='near' else 2048
s=(p/'render_cp052_sun_depth.py').read_text()
s=s.replace("S=np.array([.22638590955013188,.6904899025715255,.687002994465035])","S=np.array(json.load(open(p/'data/cp064-analytic-sky.json'))['solar_direction'])")
s=s.replace("W,H=(3072,3072)",f"W,H=({size},{size})")
s=s.replace("L=22000.;",f"L={float(extent)};").replace("P.xy/22000.",f"P.xy/{extent}.")
s=s.replace("data/cp052-sun-depth.png",f"data/cp064-{mode}-sun-depth.png").replace("data/cp052-depth-report.json",f"data/cp064-{mode}-depth-report.json")
s=s.replace("prior_observed_raw_rgb_sha256='69e01a96487eef60b78091de53772e1159ed67c80f5b825ab60be622e0468698'","depth_scope='Noon prior intentionally not compared: generic 70-degree azimuth/8-degree elevation, exact prior mesh; finite scene, no beyond-model occluders'")
assert "cp064-analytic-sky.json" in s and f"P.xy/{extent}." in s
exec(compile(s,'<CP064 generic low sun depth>', 'exec'),{'__file__':str(p/'render_cp052_sun_depth.py')})
