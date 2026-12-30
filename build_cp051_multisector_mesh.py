#!/usr/bin/env /usr/bin/python3
"""Three disjoint dated native-source terrain regions integrated in one
optional high-model panorama. No real summit/current/access claim."""
from pathlib import Path
p=Path(__file__).parent;s=(p/'build_cp032_native_terrain.py').read_text()
a=s.index("q=json.load(open(d/'cp032-source-audit.json'))");b=s.index("bounds=json.load",a)
s=s[:a]+'''
q=json.load(open(d/'cp051-multisector-source-report.json'));protected=json.load(open(d/'cp051-multisector-visible-audit.json'))['past_source_rectangles_excluded']
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
sources=[]
for r in q['selected']:
 tag=r['tag'];meta=r['qualification']
 for k in ['dem','aux']:assert sha(d/f'cp051-{tag}-{k}.tif')==meta['source_crop_checksums'][k]
 ds=gdal.Open(str(d/f'cp051-{tag}-dem.tif'));src=ds.ReadAsArray();gt=ds.GetGeoTransform();aux=gdal.Open(str(d/f'cp051-{tag}-aux.tif')).ReadAsArray()
 valid=(aux[0]==1)&(aux[1]>0)&(aux[1]<=100)&np.isfinite(src)&(src>4000)&(src<9000);height=np.where(valid,src,0.);dist=distance_transform_edt(np.pad(valid,1))[1:-1,1:-1]*8
 sources.append((tag,gt,height,valid,dist))
assert len(sources)>=2
'''+s[b:]
a=s.index("near=np.asarray(cam['points']");b=s.index("oldv=np.fromfile",a)
s=s[:a]+'''
near=np.asarray(cam['points']+[[v['x'],v['z']] for v in cam['views']+cam['vista']+cam['moraine']]+[[v['x'],v['z']] for v in json.load(open(d/'cp040-peak-native-views.json'))['highest_views']+json.load(open(d/'cp040-peak-native-views.json'))['views']+json.load(open(d/'cp036-scenic-vista.json'))['views']+json.load(open(d/'cp038-region-report.json'))['views']+json.load(open(d/'cp045-harmonic-eye-report.json'))['views']],dtype=float)
offset=q['selected'][0]['qualification']['scene_fixed_offset_m'];assert all(r['qualification']['scene_fixed_offset_m']==offset for r in q['selected'])
from pyproj import Transformer
inv=Transformer.from_crs(32645,3857,always_xy=True)
boxes=[]
for tag,gt,h,valid,dist in sources:
 E=np.array([gt[0],gt[0]+h.shape[1]*8,gt[0],gt[0]+h.shape[1]*8]);N=np.array([gt[3],gt[3],gt[3]-h.shape[0]*8,gt[3]-h.shape[0]*8])
 X,Y=inv.transform(E,N);xx=(X-bounds[0])/merc*s-(o+.5)*s;zz=(bounds[3]-Y)/merc*s-(o+.5)*s
 boxes.append((xx.min()-4,xx.max()+4,zz.min()-4,zz.max()+4))
def in_boxes(x,z,margin):
 hit=np.zeros(len(x),bool)
 for a,b,c,d0 in boxes:hit|=(x>=a-margin)&(x<=b+margin)&(z>=c-margin)&(z<=d0+margin)
 return hit
def smooth(a,b,x):
 t=np.clip((x-a)/(b-a),0,1);return t*t*(3-2*t)
def factors(x,z,old):
 r=z/s+o;c=x/s+o;X=bounds[0]+(c+.5)*merc;Y=bounds[3]-(r+.5)*merc;e,n=tf.transform(X,Y)
 pd=np.full(len(x),np.inf);radius=np.full(len(x),np.inf)
 for a,b,c,d0,_ in protected:
  pd=np.minimum(pd,np.hypot(np.maximum.reduce([a-e,e-c,np.zeros_like(e)]),np.maximum.reduce([b-n,n-d0,np.zeros_like(n)])))
 for px,pz in near:radius=np.minimum(radius,np.hypot(x-px,z-pz))
 W=np.zeros(len(x),np.float32);D=np.zeros(len(x),np.float32);T=old.copy()
 for tag,gt,h,valid,dist in sources:
  e0,n0,e1,n1=gt[0],gt[3]-h.shape[0]*8,gt[0]+h.shape[1]*8,gt[3]
  inside=(e>e0)&(e<e1)&(n>n0)&(n<n1)&(pd>0)&(radius>100)
  if not inside.any():continue
  ii=np.flatnonzero(inside);u=(e[ii]-gt[0])/8-.5;v=(n[ii]-gt[3])/-8-.5
  support=map_coordinates(valid.astype(np.float32),[v,u],order=1,mode='constant',cval=0)
  hv=map_coordinates(h,[v,u],order=1,mode='constant',cval=0)/np.maximum(support,.00001)
  fade=map_coordinates(dist,[v,u],order=1,mode='constant',cval=0)
  regional=np.minimum.reduce([e[ii]-e0,e1-e[ii],n[ii]-n0,n1-n[ii],pd[ii]])
  w=smooth(8,48,fade)*smooth(0,90,regional)*smooth(100,180,radius[ii])*(support>.99999)
  target=hv+offset-5000;delta=target-old[ii];w*=1-smooth(100,140,np.abs(delta))
  assert not (W[ii]>0).any()
  W[ii]=w;D[ii]=delta;T[ii]=target
 return W,D,T
'''+s[b:]
# Fix input base and local bbox selection, preserve conforming tessellation.
subs={
 "p/'mesh-vb.bin'":"p/'cp049-landform-vb.bin'",
 "p/'mesh-idx.bin'":"p/'cp049-landform-idx.bin'",
 "p/'scan-color.bin'":"p/'cp049-landform-color.bin'",
 "xmin=(257-o)*s;xmax=(398-o)*s;zmin=(412-o)*s;zmax=(526-o)*s\ninbox=(v[:,0]>xmin)&(v[:,0]<xmax)&(v[:,2]>zmin)&(v[:,2]<zmax)&kind":"inbox=in_boxes(v[:,0],v[:,2],0)&kind",
 "inlocal=(v[:,0]>=xmin-55)&(v[:,0]<=xmax+55)&(v[:,2]>=zmin-55)&(v[:,2]<=zmax+55)":"inlocal=in_boxes(v[:,0],v[:,2],55)",
 "cp032-nepal-":"cp051-multisector-",
 "'cp032-mesh-report.json'":"'cp051-multisector-mesh-report.json'",
 "'offset_scope':'scene consistency fitted frozen stable training blocks; not EGM2008 datum conversion or physical source alteration'":"'offset_scope':'existing CP032 relative local model offset not absolute datum conversion'",
 "'scenic_eye_and_90m_support_exact':True":"'scenic_eye_and_90m_support_exact':True,'previous_native_source_footprints_exact':True,'raw_relative_difference_taper_m':[100,140],'selected_boxes':len(sources)"
}
for a,b in subs.items():assert a in s,a;s=s.replace(a,b)
mark="assert f.max()<len(v) and np.isfinite(v).all()"
s=s.replace(mark,"""X=bounds[0]+(v[:,0]/s+o+.5)*merc;Y=bounds[3]-(v[:,2]/s+o+.5)*merc;e,n=tf.transform(X,Y);P=np.zeros(len(v),bool)
for e0,n0,e1,n1,_ in protected:P|=(e>=e0)&(e<=e1)&(n>=n0)&(n<=n1)
assert np.array_equal(v[:oldN][P[:oldN]],oldv[P[:oldN]]) and not P[oldN:].any()
"""+mark)
mark="rep={'selection'";assert s.count(mark)==1
s=s.replace(mark,"""X=bounds[0]+(v[use,0]/s+o+.5)*merc;Y=bounds[3]-(v[use,2]/s+o+.5)*merc;e,n=tf.transform(X,Y)
per=[]
for tag,gt,h,valid,dist in sources:
 sel=(e>=gt[0])&(e<=gt[0]+h.shape[1]*8)&(n>=gt[3]-h.shape[0]*8)&(n<=gt[3])
 assert sel.any()
 per.append({'source':tag,'full_weight_vertices':int(sel.sum()),'prior_fit_MAE_m':float(np.abs(baseY[use[sel]]-tt[sel]).mean()),'new_fit_MAE_m':float(np.abs(v[use[sel],1]-tt[sel]).mean())})
rep={'selection'""")
s=s.replace("(d/'cp051-multisector-mesh-report.json').write_text","rep['per_sector_full_weight_fit']=per\n(d/'cp051-multisector-mesh-report.json').write_text")
exec(compile(s,'<CP051 coherent multiple native terrain region mesh>', 'exec'),{'__file__':str(p/'build_cp032_native_terrain.py')})
