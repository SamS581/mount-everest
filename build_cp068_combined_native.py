#!/usr/bin/env /usr/bin/python3
"""Separate combined optional dated native scene. Reuse exact prior CP054
qualified source mask and independent registration, but apply to exact CP051
predecessor. NOT globally identical CP054; no real access/current terrain."""
from pathlib import Path
p=Path(__file__).parent
s=(p/'build_cp054_pleiades_near.py').read_text()
# Substitute only the independently qualified native support mask from CP054,
# rather than recreate its expanded stable proxy NPZ. Source TIFF exact hash,
# mask exact PNG and support count, same source registration/transition.
a=s.index("from scipy.ndimage import gaussian_filter");b=s.index("'''+s[b:]",a)
s=s[:a]+'''
Xoff,Yoff=q['fitted_horizontal_source_sampling_shift_m']
scene=json.load(open(d/'cp054-visible-crop-audit.json'))['selected']['bounds']
from PIL import Image
maskpath=d/'cp054-qualified-native-mask.png'
assert sha(maskpath)=='MASK_SHA'
valid=np.array(Image.open(maskpath).convert('L'))>127
assert valid.shape==src.shape and int(valid.sum())==230392
E,N=np.meshgrid(gt[0]+(np.arange(src.shape[1])+.5)*4,gt[3]-(np.arange(src.shape[0])+.5)*4)
Ee=E-Xoff;Nn=N-Yoff
inScene=(Ee>scene[0])&(Ee<scene[2])&(Nn>scene[1])&(Nn<scene[3])
assert (inScene|~valid).all() and (np.isfinite(src[valid])&(src[valid]>4000.)&(src[valid]<9000.)).all()
height=np.where(valid,src,0.)
dist=distance_transform_edt(np.pad(valid,1))[1:-1,1:-1]*4
print('exact archived CP054 qualified source mask',int(valid.sum()),flush=True)
'''+s[b:]
s=s.replace('MASK_SHA','fa24e16b96a51de001b383a7282a5e33bb9afbaea776fd19837ce1000e1f6142')
for k in ('vb','idx','color'):s=s.replace('cp047-turned-'+k+'.bin','cp051-multisector-'+k+'.bin')
s=s.replace('cp047-turned-mesh-report.json','cp051-multisector-mesh-report.json').replace("f'cp047-turned-{k}.bin'","f'cp051-multisector-{k}.bin'")
# Output separate new candidate, no overwriting existing CP054 reports.
s=s.replace('cp054-pleiades-near-','cp068-combined-native-').replace('cp054-mesh-report.json','cp068-combined-mesh-report.json')
s=s.replace("'control_strip_never_changed':True","'control_strip_never_changed':True,'exact_cp051_predecessor':True,'cp054_mask_reused_exact':True,'combined_optional_not_identical_cp054':True")
assert 'cp051-multisector-vb.bin' in s and 'cp068-combined-native-' in s
exec(compile(s,'<CP068 combined dated native candidate>', 'exec'),{'__file__':str(p/'build_cp054_pleiades_near.py')})
