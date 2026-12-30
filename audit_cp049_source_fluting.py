#!/usr/bin/env /usr/bin/python3
"""Source relief direction diagnostic; not proof of geologic morphology."""
from pathlib import Path
import json,numpy as np
from osgeo import gdal
from scipy.ndimage import gaussian_filter
p=Path(__file__).parent;d=p/'data';H=gdal.Open(str(d/'cp049-landform-dem.tif')).ReadAsArray();A=gdal.Open(str(d/'cp049-landform-aux.tif')).ReadAsArray();M=(A[0]==1)&(A[1]>0)&(A[1]<=100)&np.isfinite(H)&(H>4000)&(H<9000)
def smooth(a,sd):return gaussian_filter(np.where(M,a,0.),sd)/np.maximum(gaussian_filter(M.astype(float),sd),.001)
Q=smooth(H,2);hi=H-Q;clear=M&(gaussian_filter(M.astype(float),2)>.999);dy,dx=np.gradient(Q,8);hy,hx=np.gradient(hi,8)
G=np.hypot(dx,dy);valid=clear&(G>.35)&(G<3);dot=(hx*dx+hy*dy)/np.maximum(G,1e-6);cross=(hx*dy-hy*dx)/np.maximum(G,1e-6)
r={'scope':'Original source height field direction and uncertainty diagnostic, not independent proof of real grooves/crevasses; striping or stereo artifacts possible.','strong_slope_qualified_interior_samples':int(valid.sum()),'native_highpass_abs_quantiles_m':np.percentile(abs(hi[valid]),[50,90,99]).tolist(),'native_highpass_gradient_rms_by_raster_axis':[float(np.std(hx[valid])),float(np.std(hy[valid]))],'native_highpass_gradient_rms_down_across_slope':[float(np.std(dot[valid])),float(np.std(cross[valid]))],'author_expected_error_quantiles_m':np.percentile(A[1][valid]/10,[25,50,90,99]).tolist(),'interpretation':'Compare source high-frequency anisotropy with terrain slope; without finer same-date independent source, do not assert grooves are actual or remove source features based on appearance.'}
(d/'cp049-source-fluting-diagnostic.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2))
