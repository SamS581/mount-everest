#!/usr/bin/env /usr/bin/python3
"""Sequential immutable predecessor mesh restoration. Run only under
coordinated CPU slot; no renderer. Verify stage binary hashes independently."""
from pathlib import Path
import sys,subprocess,hashlib,json,time,resource,os
p=Path(__file__).parent;d=p/'data';expected=p/'expected-mesh';logs=p/'cp064-build-logs';logs.mkdir(exist_ok=True)
stages=[
 ('cp019-base',['node','--max-old-space-size=1200','test-lod.cjs'],None,None),
 ('cp032-nepal',['/usr/bin/python3','build_cp032_native_terrain.py'],'cp032-mesh-report.json','cp032-nepal'),
 ('cp034-pleiades',['/usr/bin/python3','build_cp034_pleiades_terrain.py'],'cp034-mesh-report.json','cp034-pleiades'),
 ('cp037-snow',['/usr/bin/python3','build_cp037_snow_skin.py'],'cp037-snow-skin-report.json','cp037-snow'),
 ('cp038-mixed',['/usr/bin/python3','build_cp038_mixed_surface.py'],'cp038-mixed-surface-report.json','cp038-mixed'),
 ('cp040-peak-native',['/usr/bin/python3','build_cp040_peak_native.py'],'cp040-peak-native-mesh-report.json','cp040-peak-native'),
 ('cp041-curved',['/usr/bin/python3','build_cp041_far_context.py'],'cp041-far-mesh-report.json','cp041-curved'),
 ('cp043-glacier',['/usr/bin/python3','build_cp043_native_glacier.py'],'cp043-mesh-report.json','cp043-glacier'),
 ('cp045-harmonic',['/usr/bin/python3','build_cp045_harmonic_mesh.py'],'cp045-harmonic-mesh-report.json','cp045-harmonic'),
 ('cp047-turned',['/usr/bin/python3','build_cp047_turned_native.py'],'cp047-turned-mesh-report.json','cp047-turned'),
 ('cp049-landform',['/usr/bin/python3','build_cp049_peak_landform.py'],'cp049-landform-mesh-report.json','cp049-landform'),
 ('cp051-multisector',['/usr/bin/python3','build_cp051_multisector_mesh.py'],'cp051-multisector-mesh-report.json','cp051-multisector')]
def sha(f):return hashlib.file_digest(open(f,'rb'),'sha256').hexdigest()
start=int(sys.argv[1]);end=int(sys.argv[2]);assert 0<=start<=end<len(stages)
env=dict(os.environ,OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
report=[]
for name,cmd,rf,mesh in stages[start:end+1]:
 t=time.monotonic()
 print('start',name,flush=True)
 with (logs/f'{name}.log').open('w') as f:
  r=subprocess.run(cmd,cwd=p,env=env,stdout=f,stderr=subprocess.STDOUT);assert r.returncode==0,(name,r.returncode,(logs/f'{name}.log').read_text()[-3000:])
 if mesh:
  q=json.load(open(expected/rf))
  if name=='cp041-curved':exp=next(v['mesh_hashes'] for v in q['variants'] if v['variant']=='curved')
  else:exp=q.get('mesh_hashes',q.get('hashes'))
  assert exp is not None,(name,q.keys())
  local={k:sha(p/f'{mesh}-{k}.bin') for k in ['vb','idx','color']}
  assert all(local[k]==exp[k] for k in local),(name,local,exp)
 else:
  local={k:sha(p/f) for k,f in [('vb','mesh-vb.bin'),('idx','mesh-idx.bin'),('color','scan-color.bin'),('shadow','shadow-raster.bin'),('camera','egl-camera.json')]}
  q=json.load(open(p/'lod-test-report.json'));assert q['vertices']==1084118 and q['triangles']==1916678 and q['status']=='passed'
 report.append(dict(stage=name,hashes=local,seconds=time.monotonic()-t,cumulative_child_peak_rss_KiB=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss))
 (d/f'cp064-mesh-restore-phase-{start:02d}-{end:02d}.json').write_text(json.dumps({'scope':'Exact predecessor public source geometry reconstruction; no rendering. Stage hash checks match committed prior output.', 'stages':report},indent=2))
 print('verified',name,report[-1]['seconds'],resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss,flush=True)
