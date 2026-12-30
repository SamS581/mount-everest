#!/usr/bin/env /usr/bin/python3
"""Separate conservative native 8m source peak patch, existing coarse geometry
preserved outside qualified source. No surveyed exact summit/current claims.
"""
from pathlib import Path
p=Path(__file__).parent;s=(p/'build_cp032_native_terrain.py').read_text()
subs={
 "'cp032-source-audit.json'":"'cp040-summit-source-audit.json'",
 "cp032-nepaldtm-":"cp040-summit-native-",
 "offset=-q['stable_source_proxy_training']['median_m']":"offset=q['scene_fixed_offset_m']",
 "near=np.asarray(cam['points']+[[x['x'],x['z']] for x in cam['vista']+cam['moraine']],dtype=float)":"near=np.asarray(cam['points']+[[x['x'],x['z']] for x in cam['vista']+cam['moraine']]+[[json.load(open(d/'cp036-scenic-vista.json'))['views'][0]['x'],json.load(open(d/'cp036-scenic-vista.json'))['views'][0]['z']],[json.load(open(d/'cp038-region-report.json'))['views'][0]['x'],json.load(open(d/'cp038-region-report.json'))['views'][0]['z']]],dtype=float);basePeak=json.load(open(d/'cp040-peak-baseline.json'))['views'][0];PX,PZ=basePeak['x'],basePeak['z']",
 "regional=np.minimum.reduce([(r-412)*s,(526-r)*s,(c-257)*s,(398-c)*s])":"regional=1500-np.maximum(np.abs(x-PX),np.abs(z-PZ))",
 "w=smooth(8,100,fade)":"w=smooth(8,48,fade)",
 "w*=1-smooth(100,145,np.abs(delta))":"w*=1-smooth(140,220,np.abs(delta))",
 "p/'mesh-vb.bin'":"p/'cp038-mixed-vb.bin'",
 "p/'mesh-idx.bin'":"p/'cp038-mixed-idx.bin'",
 "p/'scan-color.bin'":"p/'cp038-mixed-color.bin'",
 "xmin=(257-o)*s;xmax=(398-o)*s;zmin=(412-o)*s;zmax=(526-o)*s":"xmin=PX-1500;xmax=PX+1500;zmin=PZ-1500;zmax=PZ+1500",
 "range(2)":"range(3)",
 "(lens>13.8)":"(lens>7.8)",
 "cp032-nepal-vb.bin":"cp040-peak-native-vb.bin",
 "cp032-nepal-idx.bin":"cp040-peak-native-idx.bin",
 "cp032-nepal-color.bin":"cp040-peak-native-color.bin",
 "'cp032-mesh-report.json'":"'cp040-peak-native-mesh-report.json'",
 "f'cp032-nepal-{x}.bin'":"f'cp040-peak-native-{x}.bin'",
 "'selection':'candidate optional dated scene only'":"'selection':'candidate optional peak-region native dated study only'",
 "'offset_scope':'scene consistency fitted frozen stable training blocks; not EGM2008 datum conversion or physical source alteration'":"'offset_scope':'use existing CP032 fixed source-to-scene offset; NOT official peak height adjustment, datum conversion or physical source alteration'",
 "'scenic_eye_and_90m_support_exact':True":"'scenic_eye_and_90m_support_exact':True,'source_peak_raw_m':q['published_source_crop_peak_m'],'maximum_render_model_elevation_m':float(v[:,1].max()+5000),'prior_model_peak_m':q['prior_model_peak_m'],'source_mask_transition_m':[8,48],'outlier_transition_m':[140,220]"
}
for a,b in subs.items():
 assert a in s,a
 s=s.replace(a,b)
exec(compile(s,'<CP040 native high peak geometry>', 'exec'),{'__file__':str(p/'build_cp032_native_terrain.py')})
