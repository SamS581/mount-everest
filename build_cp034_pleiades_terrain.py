#!/usr/bin/env /usr/bin/python3
"""Separate March2017 local 4m terrain overlay atop exact CP032 dated study.
Reuse the CP032 shared-edge split algorithm; all substitutions asserted."""
from pathlib import Path
p=Path(__file__).parent
s=(p/'build_cp032_native_terrain.py').read_text()
a=s.index("q=json.load(open(d/'cp032-source-audit.json'))")
b=s.index("b=json.load",a) if "b=json.load" in s[a:] else s.index("bounds=json.load",a)
s=s[:a]+'''
q=json.load(open(d/'cp034-source-alignment-report.json'))
assert q['selected_for_source_geometry_test'] and q['held_bare_stable_proxy_aligned']['MAE_m']<2
acq=json.load(open(d/'cp034-pleiades-crop-acquisition.json'))
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
assert sha(d/'cp034-pleiades-2017-crop.tif')==acq['crop_sha256']
ds=gdal.Open(str(d/'cp034-pleiades-2017-crop.tif'));src=ds.ReadAsArray();gt=ds.GetGeoTransform()
# Source geotiff exact 4m native. Compare coarse-consistent component
# against independent HMA quality mask; don't misinterpret different date.
from scipy.ndimage import gaussian_filter
h8=gdal.Open(str(d/'cp032-nepaldtm-dem.tif'));H8=h8.ReadAsArray();hg=h8.GetGeoTransform()
aux=gdal.Open(str(d/'cp032-nepaldtm-aux.tif')).ReadAsArray()
hv=(aux[0]==1)&(aux[1]>0)&(aux[1]<=100)&np.isfinite(H8)&(H8>4000)&(H8<9000)
valid0=np.isfinite(src)&(src>4000)&(src<9000)
Xoff,Yoff=q['fitted_horizontal_source_sampling_shift_m']
E,N=np.meshgrid(gt[0]+(np.arange(src.shape[1])+.5)*4,gt[3]-(np.arange(src.shape[0])+.5)*4)
U=(E-Xoff-hg[0])/hg[1]-.5;V=(N-Yoff-hg[3])/hg[5]-.5
hmask=map_coordinates(hv.astype(np.float32),[V,U],order=1,mode='constant',cval=0)
prior=map_coordinates(np.where(hv,H8,0.),[V,U],order=1,mode='constant',cval=0)/np.maximum(hmask,.00001)
P8=gaussian_filter(np.where(valid0,src,0.),.8)/np.maximum(.001,gaussian_filter(valid0.astype(np.float32),.8))
residual=np.abs(P8-prior-q['fitted_vertical_P_minus_NepalDTM_m'])
# Exclude big cross-source discrepancies (date, stereo or surface uncertainty,
# not assumed change). Actual 4m morphology retained within support.
valid=valid0&(hmask>.99999)&(residual<18.)
height=np.where(valid,src,0.)
dist=distance_transform_edt(np.pad(valid,1))[1:-1,1:-1]*4
print('valid 4m source supported by cross-sensor residual <=18m',int(valid.sum()),'area m2',int(valid.sum()*16),flush=True)
'''+s[b:]
subs={
 "offset=-q['stable_source_proxy_training']['median_m']":"offset=-q['fitted_vertical_P_minus_NepalDTM_m']+q['cp032_scene_offset_m']",
 "u=(e-gt[0])/8-.5;v=(n-gt[3])/-8-.5":"u=(e+Xoff-gt[0])/4-.5;v=(n+Yoff-gt[3])/-4-.5",
 "w=smooth(8,100,fade)":"w=smooth(8,65,fade)",
 "w*=1-smooth(100,145,np.abs(delta))":"w*=1-smooth(12,25,np.abs(delta))",
 "p/'mesh-vb.bin'":"p/'cp032-nepal-vb.bin'",
 "p/'mesh-idx.bin'":"p/'cp032-nepal-idx.bin'",
 "p/'scan-color.bin'":"p/'cp032-nepal-color.bin'",
 "(lens>13.8)":"(lens>6.9)",
 "cp032-nepal-vb.bin');f.astype":"cp034-pleiades-vb.bin');f.astype",
 "cp032-nepal-idx.bin');vc.tofile":"cp034-pleiades-idx.bin');vc.tofile",
 "cp032-nepal-color.bin')":"cp034-pleiades-color.bin')",
 # Last string also appears as input path except with a comma; safe.
 "'cp032-mesh-report.json'":"'cp034-mesh-report.json'",
 "f'cp032-nepal-{x}.bin'":"f'cp034-pleiades-{x}.bin'",
 "'source_expected_error_max_m':10":"'source_expected_error_max_m_for_independent_HMA_mask':10,'native_Pleiades_source_posting_m':4,'qualified_4m_cross_sensor_source_cells':int(valid.sum()),'cross_sensor_smoothed_residual_limit_m':18,'source_epoch':'2017-03-23, local optional replacement within CP032 dated context'",
 "'selection':'candidate optional dated scene only'":"'selection':'candidate optional March2017 local terrain study only'",
 "'offset_scope':'scene consistency fitted frozen stable training blocks; not EGM2008 datum conversion or physical source alteration'":"'offset_scope':'independent 2017-to-HMA relative alignment plus exact CP032 scene offset, not datum conversion or raw source alteration','horizontal_source_sampling_offset_m':[Xoff,Yoff]"
}
for a,b in subs.items():
 assert a in s,a
 s=s.replace(a,b)
# Correct geometry source color input after output path replacement if needed.
s=s.replace("oldc=np.fromfile(p/'cp034-pleiades-color.bin',","oldc=np.fromfile(p/'cp032-nepal-color.bin',")
# Output paths verify never overwrite selected CP032.
assert "v.astype('<f4').tofile(p/'cp034-pleiades-vb.bin')" in s
assert "f.astype('<u4').tofile(p/'cp034-pleiades-idx.bin')" in s
assert "vc.tofile(p/'cp034-pleiades-color.bin')" in s
exec(compile(s,'<CP034 source-conforming 4m geometry>', 'exec'),{'__file__':str(p/'build_cp032_native_terrain.py')})
