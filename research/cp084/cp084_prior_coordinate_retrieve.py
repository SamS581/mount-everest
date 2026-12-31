import urllib.request,hashlib,json,concurrent.futures
from pathlib import Path
from zipfile import ZipFile
p=Path('.');m=json.load(open('cp084-visibility-input.json'))['archive_manifest'];prev=json.load(open('../cp082-audit/cp051-multisector-visible-audit.json'));base='https://raw.githubusercontent.com/SamS581/mount-everest/7f9d67717c26652b34278d3ff6c7187690d0de65/data/'
# The six exact components of prior fixed1/translated5 span all four archives.
want={f'egl-cp051-peak-world-{ax}-view-{i}.png' for ax in ['x','y','z'] for i in [1,5]}
sizes=[1322893,1375488,1453158,1173897]
assert sum(sizes)<=5400000
def get(t):
 a,size=t;f=p/a['path']
 q=urllib.request.Request(base+a['path'],headers={'Accept-Encoding':'identity'})
 with urllib.request.urlopen(q,timeout=45) as r:
  assert r.status==200
  b=r.read(size+1);assert len(b)==size,(len(b),size)
 assert hashlib.sha256(b).hexdigest()==a['sha256']
 f.write_bytes(b)
 with ZipFile(f) as z:
  assert set(z.namelist())==set(a['files'])
  for name in set(z.namelist())&want:
   raw=z.read(name);assert hashlib.sha256(raw).hexdigest()==prev['actual_coordinate_raw_sha256'][name];(p/name).write_bytes(raw)
 print(a['path'],len(b),flush=True);return size
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as ex: used=sum(ex.map(get,zip(m,sizes)))
assert all((p/f).is_file() for f in want) and used<=5400000
print('verified six exact actual coordinates',used,flush=True)
