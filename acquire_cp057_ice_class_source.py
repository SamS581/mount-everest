#!/usr/bin/env python3
"""Small open source mapped ice/debris spatial class evidence, 2016 only.
No exact cliff morphology, current conditions, real routes or safety advice."""
from pathlib import Path
from urllib.request import Request,urlopen
import hashlib,json,zipfile
p=Path(__file__).parent;d=p/'data';cache=d/'cp057-source';cache.mkdir(exist_ok=True)
meta=cache/'zenodo-record.json'
if not meta.exists():meta.write_bytes(urlopen(Request('https://zenodo.org/api/records/4897357',headers={'User-Agent':'Everest virtual scene source audit','Accept':'application/json'}),timeout=40).read(200000))
j=json.loads(meta.read_text());assert j['metadata']['license']['id']=='cc-by-4.0' and j['metadata']['access_right']=='open'
f=j['files'][0];assert f['key']=='FINAL_OUTLINES.zip' and f['size']==1146036 and f['checksum']=='md5:4479644104c520d82dc93a9ad2da8a6a'
z=cache/f['key']
if not z.exists():
 with urlopen(Request(f['links']['self'],headers={'User-Agent':'Everest virtual scene source audit'}),timeout=60) as r:raw=r.read(f['size']+1)
 assert len(raw)==f['size'] and hashlib.md5(raw).hexdigest()==f['checksum'][4:];z.write_bytes(raw)
assert z.stat().st_size==f['size'] and hashlib.md5(z.read_bytes()).hexdigest()==f['checksum'][4:]
with zipfile.ZipFile(z) as Z:
 assert Z.testzip() is None
 files=[dict(name=v.filename,bytes=v.file_size,crc32=f'{v.CRC:08x}') for v in Z.infolist()]
 for v in files:print(v)
rec=dict(scope='Source mapped exposed ice/pond/debris classes only; 2016 Pléiades 2m and Sentinel2 10m/20m inputs, separate dates March2017 DEM and other context, no actual current condition or precise 3D cliff morphology.',doi='https://doi.org/10.5281/zenodo.4897357',article='https://doi.org/10.1016/j.rse.2020.112201',article_open_pdf='https://www.research-collection.ethz.ch/server/api/core/bitstreams/10c176e5-054f-42fb-bb50-be9f7bb3d8ec/content',credit='Kneib, Miles, Jola, Buri, Herreid, Bhattacharya, Watson, Bolch, Quincey, Pellicciotti (2021)',license='CC BY 4.0 https://creativecommons.org/licenses/by/4.0/',archive_url=f['links']['self'],archive_bytes=f['size'],archive_md5=f['checksum'],archive_sha256=hashlib.sha256(z.read_bytes()).hexdigest(),publisher_metadata_sha256=hashlib.sha256(meta.read_bytes()).hexdigest(),archive_members=files,khumbu_pleiades_date='2016-05-16',khumbu_sentinel_date='2016-05-23',source_limits='Authors describe automated classification of exposed ice patches, sometimes shallow and debris coated; not all true cliffs. Pléiades 2m spectral curvature, Sentinel LSU-s, uncertain temporal changes, no precise surveyed shape.')
(d/'cp057-ice-class-acquisition.json').write_text(json.dumps(rec,indent=2));print(rec['archive_sha256'])
