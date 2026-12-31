import numpy as np,hashlib,json,time,resource
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
p=Path('.');t=time.monotonic()
def dig(f):
 with f.open('rb') as s:return hashlib.file_digest(s,'sha256').hexdigest()
base=json.load(open('expected-mesh/cp047-turned-mesh-report.json'))['mesh_hashes'];expected=json.load(open('cp090-cp054-exact-replay-report.json'))['buffers']
for k,h in base.items():assert dig(p/f'cp047-turned-{k}.bin')==h
for k,r in expected.items():assert dig(p/f'cp054-pleiades-near-{k}.bin')==r['sha256']
V0=np.memmap('cp047-turned-vb.bin',dtype='<u4',mode='r').reshape(-1,8);V1=np.memmap('cp054-pleiades-near-vb.bin',dtype='<u4',mode='r').reshape(-1,8)
F0=np.memmap('cp047-turned-idx.bin',dtype='<u4',mode='r').reshape(-1,3);F1=np.memmap('cp054-pleiades-near-idx.bin',dtype='<u4',mode='r').reshape(-1,3)
C0=np.memmap('cp047-turned-color.bin',dtype='u1',mode='r').reshape(-1,4);C1=np.memmap('cp054-pleiades-near-color.bin',dtype='u1',mode='r').reshape(-1,4)
assert len(V0)==len(C0) and len(V1)==len(C1) and len(V1)>len(V0)
# Original vertex records and appended records only; no geometry computation.
ids=[]
for i in range(0,len(V0),100000):
 z=np.flatnonzero(np.any(V0[i:i+100000]!=V1[i:min(i+100000,len(V0))],axis=1))
 ids.append(z+i)
ids=np.concatenate(ids).astype('<u4')
assert np.array_equal(C0,C1[:len(C0)])
# Exact retained original faces occur in original order before appended faces.
# Recover by actual ordered comparisons, never re-triangulate.
keep=np.ones(len(F0),bool);i=j=0
while i<len(F0) and j<len(F1):
 n=min(2048,len(F0)-i,len(F1)-j)
 eq=np.all(F0[i:i+n]==F1[j:j+n],axis=1);k=np.flatnonzero(~eq)
 if not len(k):i+=n;j+=n;continue
 m=int(k[0]);i+=m;j+=m
 needle=F1[j];found=None;start=i+1;step=64
 while start<len(F0):
  end=min(len(F0),start+step);matches=np.flatnonzero(np.all(F0[start:end]==needle,axis=1))
  if len(matches):found=start+int(matches[0]);break
  start=end;step=min(step*2,100000)
 if found is None:keep[i:]=False;break
 keep[i:found]=False;i=found
if j==len(F1) and i<len(F0):keep[i:]=False
assert int(keep.sum())==j
parts={'vertex-ids.u32':ids.tobytes(),'vertex-replacement.u32':V1[ids].astype('<u4').tobytes(),
       'vertex-appended.u32':V1[len(V0):].astype('<u4').tobytes(),
       'face-keep.packbits':np.packbits(keep,bitorder='little').tobytes(),
       'face-appended.u32':F1[j:].astype('<u4').tobytes(),'color-appended.u8':C1[len(C0):].tobytes()}
meta={'scope':'Lossless exact CP054 delta against immutable CP047 triple; no source or geometry generation, no runtime or access/conditions claim',
      'base_sha256':base,'target':expected,'base_vertices':len(V0),'base_triangles':len(F0),'target_vertices':len(V1),'target_triangles':len(F1),
      'changed_original_vertices':len(ids),'retained_original_triangles':j,'appended_triangles':len(F1)-j,
      'members':{n:{'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()} for n,b in parts.items()}}
zpath=p/'Everest-CP090-exact-CP054-delta.zip';assert not zpath.exists()
with ZipFile(zpath,'w',compression=ZIP_DEFLATED,compresslevel=1) as z:
 for n,b in parts.items():z.writestr(n,b)
 z.writestr('manifest.json',json.dumps(meta,indent=2))
 for n in ['cp090-cp054-exact-replay-report.json','cp090-cp054-exact-replay.log','data/cp054-mesh-report.json','data/cp054-qualified-native-mask.png','replay_cp054_exact_mask.py','pack_cp054_exact_delta.py']:z.write(n,n)
# Readback from actual archive, reconstruct target SHA without retaining new buffers.
with ZipFile(zpath) as z:
 rd={n:z.read(n) for n in parts};assert all(len(rd[n])==r['bytes'] and hashlib.sha256(rd[n]).hexdigest()==r['sha256'] for n,r in meta['members'].items())
 iv=np.frombuffer(rd['vertex-ids.u32'],dtype='<u4');rv=np.frombuffer(rd['vertex-replacement.u32'],dtype='<u4').reshape(-1,8)
 vk=hashlib.sha256();fk=hashlib.sha256();ck=hashlib.sha256()
 for i in range(0,len(V0),100000):
  a,b=np.searchsorted(iv,[i,min(i+100000,len(V0))]);v=np.array(V0[i:i+100000],copy=True);v[iv[a:b]-i]=rv[a:b];vk.update(v.tobytes())
 vk.update(rd['vertex-appended.u32'])
 K=np.unpackbits(np.frombuffer(rd['face-keep.packbits'],dtype='u1'),bitorder='little')[:len(F0)].astype(bool)
 for i in range(0,len(F0),100000):fk.update(F0[i:i+100000][K[i:i+100000]].tobytes())
 fk.update(rd['face-appended.u32'])
 for i in range(0,len(C0),100000):ck.update(C0[i:i+100000].tobytes())
 ck.update(rd['color-appended.u8'])
 hashes={'vb':vk.hexdigest(),'idx':fk.hexdigest(),'color':ck.hexdigest()}
 assert all(hashes[k]==r['sha256'] for k,r in expected.items()),hashes
rep={'archive_bytes':zpath.stat().st_size,'archive_sha256':dig(zpath),'archive_md5':hashlib.md5(zpath.read_bytes()).hexdigest(),'exact_readback_target_sha256':hashes,'changed_original_vertices':len(ids),'removed_original_triangles':int((~keep).sum()),'appended_triangles':len(F1)-j,'elapsed_s':time.monotonic()-t,'peak_rss_KiB':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}
(p/'cp090-delta-verification.json').write_text(json.dumps(rep,indent=2)+'\n');print(json.dumps(rep,indent=2))

