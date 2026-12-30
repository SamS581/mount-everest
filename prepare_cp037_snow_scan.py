#!/usr/bin/env /usr/bin/python3
"""Authoritative generic CC0 Snow02 displacement. Store undersampled exact derived map."""
from pathlib import Path
import hashlib,json
from osgeo import gdal
import numpy as np
p=Path(__file__).parent
f=p/'cp037-snow02-disp.png'
sha=lambda k:hashlib.sha256(k.read_bytes()).hexdigest()
assert sha(f)=='7ea857f5b1f4c3f4cf99471fbd9e4b5885d25e5e79296a9d9aedd39bbf7035c4'
d=gdal.Open(str(f));h=d.GetRasterBand(1).ReadAsArray()
assert h.shape==(1024,1024) and h.dtype==np.uint16
small=np.round(h.reshape(256,4,256,4).mean(axis=(1,3))).astype('<u2')
out=p/'data/cp037-snow02-256-height.u16';small.tofile(out)
rep={'author':'Rob Tuytel','title':'Snow 02','rights':'CC0','asset_page':'https://polyhaven.com/a/snow_02','license':'https://polyhaven.com/license','url':'https://dl.polyhaven.org/file/ph-assets/Textures/png/1k/snow_02/snow_02_disp_1k.png','source_sha256':sha(f),'source_bytes':f.stat().st_size,'source_pixels':[1024,1024],'source_bits':16,'real_generic_scan_width_m':2,'derived_size':[256,256],'derived_sha256':sha(out),'derived_filter':'4x4 box-average 16-bit grayscale; alpha unused','derived_percentiles':np.percentile(small,[0,1,50,99,100]).tolist(),'scope':'Generic CC0 scan, not site-specific. Absolute snow thickness not established; physical relief amplitude and broader drift shape in proposed skin modeled only.'}
(p/'data/cp037-snow-scan-report.json').write_text(json.dumps(rep,indent=2)+'\n');print(rep)
