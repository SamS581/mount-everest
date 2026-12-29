#!/usr/bin/env python3
"""Build a compact, offline Everest regional terrain from Mapzen Terrarium PNGs.

No route, climbing guidance, current ice/hazard condition, or photogrammetric
claim. A DEM is the source of broad terrain only; surface appearance is inferred.
"""
from __future__ import annotations
import argparse, base64, datetime, hashlib, io, json, math
from pathlib import Path
from urllib.request import urlopen
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image

# A two-by-two-tile regional terrain; coordinates specify source raster bounds
# (not an itinerary). North-up tile row order is maintained.
Z, X0, Y0, TILES = 12, 3036, 1715, 2
SOURCE = "https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png"
ATTRIBUTION = ("Terrain Tiles, Mapzen / Tilezen. Global SRTM and GMTED2010 terrain data "
               "courtesy of the U.S. Geological Survey. NOAA ETOPO1 terrain data. "
               "Source: https://registry.opendata.aws/terrain-tiles/; "
               "https://github.com/tilezen/joerd/blob/master/docs/attribution.md")
N=256
def decode(raw: bytes) -> np.ndarray:
    with Image.open(io.BytesIO(raw)) as im:
        a = np.asarray(im.convert("RGB"), dtype=np.float32)
        if a.shape != (256,256,3): raise ValueError(f"unexpected tile shape {a.shape}")
        return a[:,:,0]*256+a[:,:,1]+a[:,:,2]/256-32768

def load_tile(args):
    x,y,cache=args
    url=SOURCE.format(z=Z,x=x,y=y)
    file=cache/f"{Z}-{x}-{y}.png"
    if file.exists(): raw=file.read_bytes()
    else:
        with urlopen(url, timeout=30) as r: raw=r.read()
        # Explicit tiny image cache, not a download of unneeded data.
        file.write_bytes(raw)
    elevation=decode(raw)
    if elevation.min() < 1000 or elevation.max() > 10000:
        raise ValueError(f"invalid local tile range {elevation.min()}..{elevation.max()}")
    return x,y,elevation,dict(url=url,sha256=hashlib.sha256(raw).hexdigest(),bytes=len(raw))

def prepare(directory:Path):
    directory.mkdir(parents=True,exist_ok=True)
    cache=directory/'source-cache'
    cache.mkdir(exist_ok=True)
    raster=np.empty((TILES*256,TILES*256),dtype=np.float32)
    tiles=[]
    with ThreadPoolExecutor(max_workers=2) as pool:
        seq=[(x,y,cache) for y in range(Y0,Y0+TILES) for x in range(X0,X0+TILES)]
        for x,y,a,meta in pool.map(load_tile,seq):
            raster[(y-Y0)*256:(y-Y0+1)*256,(x-X0)*256:(x-X0+1)*256] = a
            tiles.append(meta)
    # Store every second pixel: preserves measured sample values (to nearest
    # metre) without a procedural elevation layer. No vertical exaggeration.
    a=raster[::2,::2].round().astype("<i2")
    # Local metric approximation to Web Mercator at raster center latitude.
    n=2**Z
    lat=math.degrees(math.atan(math.sinh(math.pi*(1-2*(Y0+TILES/2)/n))))
    step=40075016.68557849*math.cos(math.radians(lat))/n/256*2
    # Estimate downsampling error between source and a bilinear reconstruction.
    # Avoid the last odd row/column, which would require extrapolation.
    recon=np.empty((511,511),dtype=np.float32)
    recon[::2,::2]=a
    recon[::2,1::2]=(a[:,:-1].astype(np.float32)+a[:,1:])/2
    recon[1::2,::2]=(a[:-1].astype(np.float32)+a[1:])/2
    recon[1::2,1::2]=(a[:-1,:-1].astype(np.float32)+a[1:,:-1]+a[:-1,1:]+a[1:,1:])/4
    err=np.abs(recon-raster[:511,:511])
    output=dict(schema=1,width=N,height=N,step_m=step,projection="local east-up-south; Web Mercator reduced by cos(center latitude); metric approximation",
        vertical_units="meters, unexaggerated source elevation",height_encoding="base64 little-endian int16 metres, row-major north to south",
        heights_b64=base64.b64encode(a.tobytes()).decode(),sha256=hashlib.sha256(a.tobytes()).hexdigest(),
        source_access_date=datetime.datetime.now(datetime.timezone.utc).date().isoformat(), tiles=tiles, attribution=ATTRIBUTION,
        extent_m=[step*(N-1),step*(N-1)],source_sample_count=int(raster.size),mesh_sample_count=int(a.size),
        source_elevation_m=[float(raster.min()),float(raster.max())],mesh_elevation_m=[int(a.min()),int(a.max())],
        reconstruction_mae_m=float(err.mean()),reconstruction_p95_m=float(np.percentile(err,95)),
        limitations=["Broad topography only; source and interpolation errors", "No claim of current glacier or snow conditions", "No real ascent route or safety guidance"])
    (directory/'terrain.json').write_text(json.dumps(output,separators=(',',':'))+'\n')
    report={k:v for k,v in output.items() if k!='heights_b64'}
    (directory/'terrain-report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path,default=Path(__file__).parent/'data')
    prepare(p.parse_args().out)
