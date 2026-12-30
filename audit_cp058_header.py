#!/usr/bin/env python3
"""Read bounded actual TIFF metadata only, no interpreted imagery or geometry."""
import struct,json,hashlib
from pathlib import Path
p=Path(__file__).parent/'data/cp058-source-header'
f=p/'2015_Ortho.tif.prefix';h=(f.read_bytes()[:8] if f.is_file() else (p/'2015_Ortho.tif.header').read_bytes());assert h[:2]==b'II';magic,off=struct.unpack_from('<HI',h,2);assert magic==42
tail=(p/'2015_Ortho.tif.tail').read_bytes();assert off==27468026;n,=struct.unpack_from('<H',tail,0);d={}
for i in range(n):
 tag,typ,count,ptr=struct.unpack_from('<HHII',tail,2+12*i)
 typ_sizes={2:1,3:2,4:4,12:8};ln=typ_sizes[typ]*count
 raw=tail[2+12*i+8:2+12*i+8+ln] if ln<=4 else tail[ptr-off:ptr-off+ln];assert len(raw)==ln,tag
 if typ==2:val=raw.decode('ascii').rstrip('\0')
 elif typ==3:val=struct.unpack('<'+'H'*count,raw)
 elif typ==4:val=struct.unpack('<'+'I'*count,raw)
 else:val=struct.unpack('<'+'d'*count,raw)
 d[tag]=val[0] if count==1 and typ!=2 else val
w,H=d[256],d[257];sx,sy,_=d[33550];_,_,_,X,Y,_=d[33922];geo=d[34735];keys={geo[4+i*4]:geo[7+i*4] for i in range(geo[3])};epsg=keys[3072]
assert (w,H,sx,sy,epsg)==(1286,3152,5.,5.,32645)
# Metadata only; no actual registered DEM pair, no raster tile decoded.
r=dict(scope='Exact incomplete TIFF metadata; DEM official source failed twice; no paired alignment or pixel validity/actual imagery/render claim.',size=[w,H],posting_m=[sx,sy],epsg=epsg,origin_edge=[X,Y],bounds_edge=[X,Y-H*sy,X+w*sx,Y],area_rectangle_km2=w*H*sx*sy/1e6,tile_shape=[d[322],d[323]],tile_count=len(d[324]),LZW=d[259]==5,bits_per_band=d[258],sample_format=d[339],photometric=d[262],nodata=d[42113],band_semantics='No explicit RGB roles in metadata; photometric MINISBLACK, four generic bands, no verified colors',offsets_bounds=[min(d[324]),max(a+b for a,b in zip(d[324],d[325]))],actual_bytes_available={'header':len(h),'tail':len(tail)},header_sha256=hashlib.sha256(h).hexdigest(),tail_sha256=hashlib.sha256(tail).hexdigest(),ifd_offset=off,dem_attempts='HTTP 503 twice, zero body retained',selection='rejected for incomplete paired access; no full asset download and no changes to prior scenes')
(p/'2015_Ortho.tif.header').write_bytes(h);(p/'tiff-metadata.json').write_text(json.dumps(r,indent=2));print(json.dumps(r,indent=2))
