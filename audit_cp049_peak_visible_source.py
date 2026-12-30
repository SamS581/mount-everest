#!/usr/bin/env /usr/bin/python3
"""CP049 actual high-peak source coverage, fixed cardinal selection, held
translations only for verification, no current or real access claim."""
from pathlib import Path
p=Path(__file__).parent;s=(p/'audit_cp047_visible_source.py').read_text()
subs={
 "cp045-near-dem.tif']":"cp045-near-dem.tif','cp047-turned-dem.tif']",
 "cam=json.load(open(d/'cp045-harmonic-eye-report.json'))['views']":"cam=[json.load(open(d/'cp040-peak-native-views.json'))['highest_views'][i] for i in [0,2,4,6,8,9]]",
 "egl-cp047-world-":"egl-cp049-peak-world-",
 "depth>400":"depth>500",
 "depth<8500":"depth<18000",
 "egl-cp045-harmonic-reanchored-view-{i}.png":"egl-cp047-candidate-peak-siblings-view-{[1,3,5,7,9,10][i-1]}.png",
 "cp047-source-overlay-view-":"cp049-peak-source-overlay-view-",
 "np.arange(480800,503200,800)":"np.arange(481200,503200,1200)",
 "np.arange(3072800,3120000,800)":"np.arange(3073200,3120000,1200)",
 "for j in [0,3]:":"for j in [0,1,2,3]:",
 "abs(v['E']-E0)<800":"abs(v['E']-E0)<1200",
 "abs(v['N']-N0)<800":"abs(v['N']-N0)<1200",
 "if sum(counts)<500:continue":"if sum(counts)<1000:continue",
 "for j in [1,2]:":"for j in [4,5]:",
 "CP045 reanchored actual poses":"CP047 highest-model actual cardinal views and exact translated companions",
 "1600m candidate crop, 800m center grid":"2400m candidate crop, 1200m center grid",
 "pixels (>400m,<8500m), two canonical views (main-facing candidate gate had no qualifying box; turned view retained as distinct scene using predeclared translated turn companions)":"pixels (>500m,<18000m), four fixed cardinal views",
 "cp047-visible-source-audit.json":"cp049-peak-visible-source-audit.json",
 "eligible=M&S&~P&(depth>500)&(depth<18000)":"eligible=M&S&~P&(depth>500)&(depth<18000)&(np.abs(residual)<=140.)",
 "four fixed cardinal views, sum clipped":"four fixed cardinal views, conservative abs relative height discrepancy <=140m (prior native taper start), sum clipped"
}
for a,b in subs.items():assert a in s,a;s=s.replace(a,b)
exec(compile(s,'<CP049 actual high-peak source coverage>', 'exec'),{'__file__':str(p/'audit_cp047_visible_source.py')})
