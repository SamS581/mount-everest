#!/usr/bin/env /usr/bin/python3
"""Dated native nearfield extension; existing CP043 source outside
bounded patch remains exact. Source resolution 8m, mesh interpolated."""
from pathlib import Path
p=Path(__file__).parent;s=(p/'build_cp032_native_terrain.py').read_text()
subs={
 "'cp032-source-audit.json'":"'cp045-source-audit.json'",
 "cp032-nepaldtm-":"cp045-near-",
 "offset=-q['stable_source_proxy_training']['median_m']":"offset=q['scene_fixed_offset_m']",
 "near=np.asarray(cam['points']+[[x['x'],x['z']] for x in cam['vista']+cam['moraine']],dtype=float)":"near=np.asarray(cam['points']+[[x['x'],x['z']] for x in cam['views']+cam['vista']+cam['moraine']]+[[v['x'],v['z']] for v in json.load(open(d/'cp040-peak-native-views.json'))['highest_views']+json.load(open(d/'cp040-peak-native-views.json'))['views']+json.load(open(d/'cp036-scenic-vista.json'))['views']+json.load(open(d/'cp038-region-report.json'))['views']],dtype=float);Q=json.load(open(d/'cp043-glacier-views.json'))['views'][0];PX,PZ=Q['x'],Q['z']",
 "regional=np.minimum.reduce([(r-412)*s,(526-r)*s,(c-257)*s,(398-c)*s])":"regional=640.-np.hypot(x-PX,z-PZ)",
 "w=smooth(8,100,fade)":"w=smooth(8,24,fade)",
 "smooth(0,160,regional)":"smooth(0,180,regional)",
 "w*=1-smooth(100,145,np.abs(delta))":"w*=1-smooth(100,145,np.abs(delta))",
 "p/'mesh-vb.bin'":"p/'cp043-glacier-vb.bin'",
 "p/'mesh-idx.bin'":"p/'cp043-glacier-idx.bin'",
 "p/'scan-color.bin'":"p/'cp043-glacier-color.bin'",
 "xmin=(257-o)*s;xmax=(398-o)*s;zmin=(412-o)*s;zmax=(526-o)*s":"xmin=PX-640;xmax=PX+640;zmin=PZ-640;zmax=PZ+640",
 "range(2)":"range(3)",
 "(lens>13.8)":"(lens>7.8)",
 "cp032-nepal-":"cp045-near-",
 "'cp032-mesh-report.json'":"'cp045-mesh-report.json'",
 "'offset_scope':'scene consistency fitted frozen stable training blocks; not EGM2008 datum conversion or physical source alteration'":"'offset_scope':'existing CP032 fixed relative local model offset, not vertical datum conversion'",
 "'scenic_eye_and_90m_support_exact':True":"'previous_unrelated_scenic_eye_and_90m_support_exact':True,'CP043_target_eye_will_be_reanchored':True,'source_validity_fade_m':[8,24],'world_radius_m':[460,640]"
}
for a,b in subs.items():
 assert a in s,a
 s=s.replace(a,b)
exec(compile(s,'<CP045 native near terrain>', 'exec'),{'__file__':str(p/'build_cp032_native_terrain.py')})
