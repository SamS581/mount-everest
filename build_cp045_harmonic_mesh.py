#!/usr/bin/env /usr/bin/python3
"""Separate CP045 inferred tiny gap version, original source untouched."""
from pathlib import Path
p=Path(__file__).parent;k=(p/'build_cp045_near_native.py').read_text()
mark="exec(compile(s,'<CP045 native near terrain>'";i=k.index(mark)
k=k[:i]+'''
mark="height=np.where(valid,src,0.)";assert s.count(mark)==1
s=s.replace(mark,"""measured_valid=valid.copy()
gap=json.load(open(d/'cp045-harmonic-audit.json'))
assert sha(d/'cp045-harmonic-height.tif')==gap['derived_hashes']['height']
assert sha(d/'cp045-harmonic-inferred-mask.tif')==gap['derived_hashes']['inferred_mask']
filled=gdal.Open(str(d/'cp045-harmonic-inferred-mask.tif')).ReadAsArray().astype(bool)
aug=gdal.Open(str(d/'cp045-harmonic-height.tif')).ReadAsArray()
assert not (filled&measured_valid).any() and np.array_equal(src[measured_valid],aug[measured_valid])
valid=measured_valid|filled
height=np.where(valid,aug,0.)""")
s=s.replace('cp045-near-vb.bin','cp045-harmonic-vb.bin').replace('cp045-near-idx.bin','cp045-harmonic-idx.bin').replace('cp045-near-color.bin','cp045-harmonic-color.bin').replace("f'cp045-near-{x}.bin'","f'cp045-harmonic-{x}.bin'").replace("'cp045-mesh-report.json'","'cp045-harmonic-mesh-report.json'")
mark="rep={'selection'";assert s.count(mark)==1
s=s.replace(mark,"""X=bounds[0]+(v[use,0]/s+o+.5)*merc;Y=bounds[3]-(v[use,2]/s+o+.5)*merc
e,n=tf.transform(X,Y);col=(e-gt[0])/8-.5;row=(n-gt[3])/-8-.5
fully_measured=map_coordinates(measured_valid.astype(np.float32),[row,col],order=1,mode='constant',cval=0)>.99999
extra={'full_weight_original_measurement_supported_vertices':int(fully_measured.sum()),'full_weight_inferred_gap_adjacent_vertices':int((~fully_measured).sum()),'measurement_supported_registered_fit_MAE_m':float(np.abs(v[use[fully_measured],1]-tt[fully_measured]).mean()),'prior_same_vertices_measured_fit_MAE_m':float(np.abs(baseY[use[fully_measured]]-tt[fully_measured]).mean()),'inferred_gap_continuation_fit_MAE_m':float(np.abs(v[use[~fully_measured],1]-tt[~fully_measured]).mean()),'inferred_gap_source_cells':int(filled.sum())}
rep={'selection'""")
s=s.replace("(d/'cp045-harmonic-mesh-report.json').write_text","rep.update(extra)\\n(d/'cp045-harmonic-mesh-report.json').write_text")
'''+k[i:]
exec(compile(k,'<CP045 separate inferred gap mesh>', 'exec'),{'__file__':str(p/'build_cp045_near_native.py')})
