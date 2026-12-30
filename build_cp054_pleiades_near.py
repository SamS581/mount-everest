#!/usr/bin/env /usr/bin/python3
"""Separate dated March2017 native 4m terrain over exact CP047 scene.
No registration-only control-strip geometry, no actual access/current conditions."""
from pathlib import Path
p=Path(__file__).parent;s=(p/'build_cp032_native_terrain.py').read_text()
a=s.index("q=json.load(open(d/'cp032-source-audit.json'))");b=s.index("bounds=json.load",a)
s=s[:a]+'''
q=json.load(open(d/'cp054-source-alignment-report.json'));assert q['selected_for_source_geometry_test'] and q['held_stable_aligned']['MAE_m']<2
a=json.load(open(d/'cp054-pleiades-crop-acquisition.json'))
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
assert sha(d/'cp054-pleiades-2017-control-crop.tif')==a['crop_sha256']
ds=gdal.Open(str(d/'cp054-pleiades-2017-control-crop.tif'));src=ds.ReadAsArray();gt=ds.GetGeoTransform()
from scipy.ndimage import gaussian_filter
H=np.load(d/'cp054-expanded-preflight-8m.npz');H8=H['D'];hg=H['gt'];hv=(H['err']>0)&(H['err']<=100)&np.isfinite(H8)&(H8>4000)&(H8<9000)
valid0=np.isfinite(src)&(src>4000)&(src<9000)
Xoff,Yoff=q['fitted_horizontal_source_sampling_shift_m']
E,N=np.meshgrid(gt[0]+(np.arange(src.shape[1])+.5)*4,gt[3]-(np.arange(src.shape[0])+.5)*4)
U=(E-Xoff-hg[0])/hg[1]-.5;V=(N-Yoff-hg[3])/hg[5]-.5
hmask=map_coordinates(hv.astype(np.float32),[V,U],order=1,mode='constant',cval=0)
prior=map_coordinates(np.where(hv,H8,0.),[V,U],order=1,mode='constant',cval=0)/np.maximum(hmask,.00001)
P8=gaussian_filter(np.where(valid0,src,0.),.8)/np.maximum(.001,gaussian_filter(valid0.astype(np.float32),.8))
residual=np.abs(P8-prior-q['fitted_vertical_P_minus_NepalDTM_m'])
scene=json.load(open(d/'cp054-visible-crop-audit.json'))['selected']['bounds'];Ee=E-Xoff;Nn=N-Yoff
inScene=(Ee>scene[0])&(Ee<scene[2])&(Nn>scene[1])&(Nn<scene[3])
valid=valid0&(hmask>.99999)&(residual<18.)&inScene
height=np.where(valid,src,0.);dist=distance_transform_edt(np.pad(valid,1))[1:-1,1:-1]*4
print('qualified actual 4m source cells',int(valid.sum()),'scene cells',int(inScene.sum()),flush=True)
# Exact source qualification height and mask proof, not inferred terrain.
from PIL import Image
Image.fromarray((valid.astype(np.uint8)*255)).save(d/'cp054-qualified-native-mask.png')
'''+s[b:]
subs={
 "near=np.asarray(cam['points']+[[x['x'],x['z']] for x in cam['vista']+cam['moraine']],dtype=float)":"near=np.asarray(cam['points']+[[x['x'],x['z']] for x in cam['views']+cam['vista']+cam['moraine']]+[[v['x'],v['z']] for v in json.load(open(d/'cp040-peak-native-views.json'))['highest_views']+json.load(open(d/'cp040-peak-native-views.json'))['views']+json.load(open(d/'cp036-scenic-vista.json'))['views']+json.load(open(d/'cp038-region-report.json'))['views']],dtype=float)",
 "offset=-q['stable_source_proxy_training']['median_m']":"offset=-q['fitted_vertical_P_minus_NepalDTM_m']+q['cp032_scene_offset_m']",
 "u=(e-gt[0])/8-.5;v=(n-gt[3])/-8-.5":"u=(e+Xoff-gt[0])/4-.5;v=(n+Yoff-gt[3])/-4-.5",
 "regional=np.minimum.reduce([(r-412)*s,(526-r)*s,(c-257)*s,(398-c)*s])":"regional=np.minimum.reduce([e-scene[0],scene[2]-e,n-scene[1],scene[3]-n])",
 "w=smooth(8,100,fade)":"w=smooth(8,65,fade)",
 "smooth(0,160,regional)":"smooth(0,90,regional)",
 "w*=1-smooth(100,145,np.abs(delta))":"w*=1-smooth(12,25,np.abs(delta))",
 "p/'mesh-vb.bin'":"p/'cp047-turned-vb.bin'",
 "p/'mesh-idx.bin'":"p/'cp047-turned-idx.bin'",
 "p/'scan-color.bin'":"p/'cp047-turned-color.bin'",
 "xmin=(257-o)*s;xmax=(398-o)*s;zmin=(412-o)*s;zmax=(526-o)*s":"inv=Transformer.from_crs(32645,3857,always_xy=True);e4=np.array([scene[0],scene[0],scene[2],scene[2]]);n4=np.array([scene[1],scene[3],scene[1],scene[3]]);X4,Y4=inv.transform(e4,n4);xx=(X4-bounds[0])/merc*s-(o+.5)*s;zz=(bounds[3]-Y4)/merc*s-(o+.5)*s;xmin=xx.min()-8;xmax=xx.max()+8;zmin=zz.min()-8;zmax=zz.max()+8",
 "(lens>13.8)":"(lens>6.9)",
 "cp032-nepal-":"cp054-pleiades-near-",
 "'cp032-mesh-report.json'":"'cp054-mesh-report.json'",
 "'source_expected_error_max_m':10":"'source_expected_error_max_m_for_8m_independent_mask':10,'native_Pleiades_posting_m':4,'qualified_4m_native_source_cells':int(valid.sum()),'scene_source_cells':int(inScene.sum()),'cross_sensor_smoothed_residual_limit_m':18",
 "'offset_scope':'scene consistency fitted frozen stable training blocks; not EGM2008 datum conversion or physical source alteration'":"'offset_scope':'2017 local independent relative alignment, plus prior HMA scene offset; no geoid correction or current claim','horizontal_source_sampling_offset_m':[Xoff,Yoff]",
 "'scenic_eye_and_90m_support_exact':True":"'unrelated_scenic_eye_and_90m_support_exact':True,'target_scene_eyes_require_reanchor':True,'geometry_only_original_scene_box':scene,'control_strip_never_changed':True"
}
for a,b in subs.items():assert a in s,a;s=s.replace(a,b)
marker="assert len(oldv)==len(oldc);oldN=len(oldv)"
s=s.replace(marker,"""original=json.load(open(d/'cp047-turned-mesh-report.json'))['mesh_hashes']
for k in ['vb','idx','color']:assert sha(p/f'cp047-turned-{k}.bin')==original[k]
"""+marker)
marker="assert f.max()<len(v) and np.isfinite(v).all()"
# Explicit original scene-boundary check, in chunks to limit memory.
s=s.replace(marker,"""for start in range(0,len(v),200000):
 Vv=v[start:start+200000];Ee,Nn=tf.transform(bounds[0]+(Vv[:,0]/s+o+.5)*merc,bounds[3]-(Vv[:,2]/s+o+.5)*merc)
 inside=(Ee>scene[0])&(Ee<scene[2])&(Nn>scene[1])&(Nn<scene[3])
 nold=min(len(Vv),max(0,oldN-start))
 assert np.array_equal(Vv[:nold][~inside[:nold]],oldv[start:start+nold][~inside[:nold]])
 assert inside[nold:].all()
"""+marker)
exec(compile(s,'<CP054 bounded native 4m terrain scene>', 'exec'),{'__file__':str(p/'build_cp032_native_terrain.py')})
