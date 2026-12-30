#!/usr/bin/env /usr/bin/python3
"""Bounded dated source-native turned landform, preserve all previous
native footprint geometry and existing eye support; no access claim."""
from pathlib import Path
p=Path(__file__).parent;s=(p/'build_cp032_native_terrain.py').read_text()
subs={
 "'cp032-source-audit.json'":"'cp047-turned-source-report.json'",
 "cp032-nepaldtm-":"cp047-turned-",
 "offset=-q['stable_source_proxy_training']['median_m']":"offset=q['scene_fixed_offset_m'];protected=json.load(open(d/'cp047-visible-source-audit.json'))['past_source_rectangles_excluded']",
 "near=np.asarray(cam['points']+[[x['x'],x['z']] for x in cam['vista']+cam['moraine']],dtype=float)":"near=np.asarray(cam['points']+[[x['x'],x['z']] for x in cam['views']+cam['vista']+cam['moraine']]+[[v['x'],v['z']] for v in json.load(open(d/'cp040-peak-native-views.json'))['highest_views']+json.load(open(d/'cp040-peak-native-views.json'))['views']+json.load(open(d/'cp036-scenic-vista.json'))['views']+json.load(open(d/'cp038-region-report.json'))['views']+json.load(open(d/'cp045-harmonic-eye-report.json'))['views']],dtype=float)",
 "regional=np.minimum.reduce([(r-412)*s,(526-r)*s,(c-257)*s,(398-c)*s])":"regional=np.minimum.reduce([e-gt[0],gt[0]+src.shape[1]*8-e,n-(gt[3]-src.shape[0]*8),gt[3]-n]);\n for e0,n0,e1,n1,_ in protected:\n  dist0=np.hypot(np.maximum.reduce([e0-e,e-e1,np.zeros_like(e)]),np.maximum.reduce([n0-n,n-n1,np.zeros_like(n)]));regional=np.minimum(regional,dist0)",
 "w=smooth(8,100,fade)":"w=smooth(8,48,fade)",
 "smooth(0,160,regional)":"smooth(0,90,regional)",
 "w*=1-smooth(100,145,np.abs(delta))":"w*=1-smooth(140,220,np.abs(delta))",
 "p/'mesh-vb.bin'":"p/'cp045-harmonic-vb.bin'",
 "p/'mesh-idx.bin'":"p/'cp045-harmonic-idx.bin'",
 "p/'scan-color.bin'":"p/'cp045-harmonic-color.bin'",
 "xmin=(257-o)*s;xmax=(398-o)*s;zmin=(412-o)*s;zmax=(526-o)*s":"xmin=-8495;xmax=-6880;zmin=1408;zmax=3030",
 "range(2)":"range(3)",
 "(lens>13.8)":"(lens>7.8)",
 "cp032-nepal-":"cp047-turned-",
 "'cp032-mesh-report.json'":"'cp047-turned-mesh-report.json'",
 "'offset_scope':'scene consistency fitted frozen stable training blocks; not EGM2008 datum conversion or physical source alteration'":"'offset_scope':'existing CP032 fixed relative local model offset, not absolute datum conversion'",
 "'scenic_eye_and_90m_support_exact':True":"'scenic_eye_and_90m_support_exact':True,'previous_native_source_footprint_protected':True,'prior_source_taper_m':90"
}
for a,b in subs.items():
 assert a in s,a
 s=s.replace(a,b)
# Independently check all previous crop original vertices geometrically exact
# in new buffer and no new inserted vertices in previous footprint.
mark="assert f.max()<len(v) and np.isfinite(v).all()"
assert mark in s
s=s.replace(mark,"""X=bounds[0]+(v[:,0]/s+o+.5)*merc;Y=bounds[3]-(v[:,2]/s+o+.5)*merc;e,n=tf.transform(X,Y)
P=np.zeros(len(v),bool)
for e0,n0,e1,n1,_ in protected:P|=(e>=e0)&(e<=e1)&(n>=n0)&(n<=n1)
assert np.array_equal(v[:oldN][P[:oldN]],oldv[P[:oldN]]) and not P[oldN:].any()
"""+mark)
exec(compile(s,'<CP047 source-defined turned landscape>', 'exec'),{'__file__':str(p/'build_cp032_native_terrain.py')})
