#!/usr/bin/env /usr/bin/python3
"""Optional dated high-peak panoramic landform, conservative relative
source qualification only; no actual summit/current/access claim."""
from pathlib import Path
p=Path(__file__).parent;k=(p/'build_cp047_turned_native.py').read_text()
subs={
 'cp047-turned-source-report.json':'cp049-landform-source-report.json',
 'cp047-turned-':'cp049-landform-',
 'cp047-visible-source-audit.json':'cp049-peak-visible-source-audit.json',
 'cp045-harmonic-vb.bin':'cp047-turned-vb.bin',
 'cp045-harmonic-idx.bin':'cp047-turned-idx.bin',
 'cp045-harmonic-color.bin':'cp047-turned-color.bin',
 'xmin=-8495;xmax=-6880;zmin=1408;zmax=3030':'xmin=-4100;xmax=-1680;zmin=1805;zmax=4235',
 "w*=1-smooth(140,220,np.abs(delta))":"w*=1-smooth(100,140,np.abs(delta))",
 'cp047-turned-mesh-report.json':'cp049-landform-mesh-report.json',
 "<CP047 source-defined turned landscape>":"<CP049 separately source-defined peak panoramic landform>"
}
# Replace explicit output mesh report before general prefix.
subs.pop('cp047-turned-mesh-report.json')
for a,b in subs.items():
 assert a in k,a
 k=k.replace(a,b)
exec(compile(k,'<CP049 bounded panoramic landform>', 'exec'),{'__file__':str(p/'build_cp047_turned_native.py')})
