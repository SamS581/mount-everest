#!/usr/bin/env python3
"""Historic terrain-derived *inferred* visual surface material, no color survey."""
import json,hashlib,base64,gzip
from pathlib import Path
import numpy as np
from scipy.ndimage import gaussian_filter,zoom
from PIL import Image
p=Path(__file__).parent;d=p/'data';a=json.loads((d/'historic-terrain-study.json').read_text());raw=base64.b64decode(a['b64']);assert hashlib.sha256(raw).hexdigest()==a['sha256'];H,W=a['height'],a['width'];Y=np.frombuffer(raw,'<i2').reshape(H,W)*a['height_scale_m']+a['height_offset_m']
step=json.loads((d/'lod-report.json').read_text())['step_m']/8
support=json.loads((d/'historic-terrain-support.json').read_text());q=support['mesh_fade_byte'];b=gzip.decompress(base64.b64decode(q['b64_gzip']));assert hashlib.sha256(b).hexdigest()==q['sha256'];fade=np.frombuffer(b,np.uint8).reshape(H,W)/255.
# Smooth geometric slope on a ~8m scale to avoid assigning all native
# stereo stripes as material boundaries. Concavity from ~25m source relief.
broad=gaussian_filter(Y,2.0);dy,dx=np.gradient(broad,step);ny=1/np.sqrt(1+dx*dx+dy*dy);concave=np.clip((gaussian_filter(Y,6.)-broad)/5.,-1,1)
def sm(a,b,x):v=np.clip((x-a)/(b-a),0,1);return v*v*(3-2*v)
fraction=sm(.40,.82,ny+.105*concave)
# All material inference. Use real terrain slope/curvature only; no current
# optical images and no measured historical snow cover/lithology.
rough=np.sqrt(np.maximum(0,gaussian_filter((Y-broad)**2,3.)))
B=sm(.45,4.,rough);ctx=np.stack([fraction,B,fade],-1)
# Near-native-derived source geometry at an ~8.4m material mask grid; not
# measured 1984 material map, avoid false high-resolution texture claims.
width,height=(W+1)//2,(H+1)//2;small=np.stack([np.asarray(Image.fromarray(ctx[:,:,i].astype(np.float32)).resize((width,height),Image.Resampling.BILINEAR)) for i in range(3)],-1)
out=np.round(np.clip(small,0,1)*255).astype(np.uint8).tobytes()
asset={'width':width,'height':height,'sha256':hashlib.sha256(out).hexdigest(),'b64':base64.b64encode(out).decode(),'encoding':'R inferred geometric snow retention, G source terrain roughness proxy, B prior historic support fade','qualification':'1984 source geometry-derived visual interpretation, not a measured historic material map. No current conditions or access.'}
(d/'cp030-material-context.json').write_text(json.dumps(asset,separators=(',',':'))+'\n');rep={'source_geometry_sha256':a['sha256'],'source_grid_m':step,'mask_dimensions':[width,height],'mask_scene_approx_m':step*2,'estimated_fraction_mean_on_full_historic_support':float(fraction[fade>.999].mean()),'valid_source_geometry_samples':int((fade>.999).sum()),'source_material_assumption':'slope/concavity and roughness from 1984 measured elevation; actual historic snow deposition, reflectance and lithology unmeasured','texture_sources':['Poly Haven Snow 02 (2m)','Rock Ground (1.5m)','Marble Cliff 06 (8.1m)'], 'mask_sha256':asset['sha256']};(d/'cp030-material-report.json').write_text(json.dumps(rep,indent=2)+'\n');print(json.dumps(rep,indent=2))
