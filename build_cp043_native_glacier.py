#!/usr/bin/env /usr/bin/python3
"""Exact old geometry outside source qualified dated terrain crop."""
from pathlib import Path
p=Path(__file__).parent;s=(p/'build_cp040_peak_native.py').read_text()
# Read CP032 shared builder directly; preserve existing optional field.
s=(p/'build_cp032_native_terrain.py').read_text()
subs={
 "'cp032-source-audit.json'":"'cp043-source-audit.json'",
 "cp032-nepaldtm-":"cp043-native-",
 "offset=-q['stable_source_proxy_training']['median_m']":"offset=q['scene_fixed_offset_m']",
 "near=np.asarray(cam['points']+[[x['x'],x['z']] for x in cam['vista']+cam['moraine']],dtype=float)":"near=np.asarray(cam['points']+[[x['x'],x['z']] for x in cam['views']+cam['vista']+cam['moraine']]+[[v['x'],v['z']] for v in json.load(open(d/'cp040-peak-native-views.json'))['highest_views']+json.load(open(d/'cp040-peak-native-views.json'))['views']+json.load(open(d/'cp036-scenic-vista.json'))['views']+json.load(open(d/'cp038-region-report.json'))['views']],dtype=float)",
 "regional=np.minimum.reduce([(r-412)*s,(526-r)*s,(c-257)*s,(398-c)*s])":"regional=np.minimum.reduce([x+7400,-4590-x,z-700,3525-z])",
 "w=smooth(8,100,fade)":"w=smooth(8,64,fade)",
 "smooth(0,160,regional)":"smooth(0,100,regional)",
 "w*=1-smooth(100,145,np.abs(delta))":"w*=1-smooth(140,220,np.abs(delta))",
 "p/'mesh-vb.bin'":"p/'cp041-curved-vb.bin'",
 "p/'mesh-idx.bin'":"p/'cp041-curved-idx.bin'",
 "p/'scan-color.bin'":"p/'cp041-curved-color.bin'",
 "xmin=(257-o)*s;xmax=(398-o)*s;zmin=(412-o)*s;zmax=(526-r)*s":"xmin=-7400;xmax=-4590;zmin=700;zmax=3525",
 "range(2)":"range(3)",
 "(lens>13.8)":"(lens>7.8)",
 "cp032-nepal-":"cp043-glacier-",
 "'cp032-mesh-report.json'":"'cp043-mesh-report.json'",
 "'offset_scope':'scene consistency fitted frozen stable training blocks; not EGM2008 datum conversion or physical source alteration'":"'offset_scope':'existing CP032 constrained relative local offset, not absolute datum conversion'",
}
# Exact original bound expression uses o not r.
subs["xmin=(257-o)*s;xmax=(398-o)*s;zmin=(412-o)*s;zmax=(526-o)*s"]=subs.pop("xmin=(257-o)*s;xmax=(398-o)*s;zmin=(412-o)*s;zmax=(526-r)*s")
for a,b in subs.items():
 assert a in s,a
 s=s.replace(a,b)
# Keep already finer source patches unchanged via fixed geographic bound. 
exec(compile(s,'<CP043 native dated glacier terrain>', 'exec'),{'__file__':str(p/'build_cp032_native_terrain.py')})
