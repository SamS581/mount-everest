#!/usr/bin/env /usr/bin/python3
"""Native qualified broad measured rocky landform and generic CC0 cliff analog.
Source dates separate, no local lithology or real route/access/safety.
"""
from pathlib import Path
import numpy as np,json,hashlib,base64
from scipy.ndimage import map_coordinates,gaussian_filter
from osgeo import gdal
from pyproj import Transformer
from PIL import Image
p=Path(__file__).parent;d=p/'data'
s=(p/'prepare_cp036_scenic_vista.py').read_text()
exec(compile(s[s.index('from pathlib import Path'):s.index('# deterministic grid')],'<CP034 qualified source>','exec'))
meta=json.load(open(d/'cp017-native-acquisition.json'));N=meta['size']
D=[]
for date in ['2024-10-28','2024-11-07','2024-11-17']:
 f=d/'satellite-cache'/f'cp017-native-{date}-scl.tif';assert hashlib.sha256(f.read_bytes()).hexdigest()==meta['dates'][date]['bands']['scl']['sha256']
 D.append(gdal.Open(str(f)).ReadAsArray())
B=(D[0]==5)&(D[1]==5)
bounds=json.load(open(d/'satellite-acquisition.json'))['grid']['bounds'];merc=(bounds[2]-bounds[0])/1024
lod=json.load(open(d/'lod-report.json'));st=lod['step_m'];o=lod['origin_px'];tf=Transformer.from_crs(3857,32645,always_xy=True)
cc,rr=meta['dem_pixel_center'];win=meta['dem_window'];scene=json.load(open(d/'cp038-region-report.json'));cam=scene['views'][0];px,pz=cam['x'],cam['z']
def grid(x,z):
 c=x/st+o;r=z/st+o;X=bounds[0]+(c+.5)*merc;Y=bounds[3]-(r+.5)*merc;ee,nn=tf.transform(X,Y)
 u=(ee+Xoff-gt[0])/4-.5;v=(nn+Yoff-gt[3])/-4-.5
 return ee,nn,u,v
x,z=np.meshgrid(np.arange(px-240,px+240.1,4),np.arange(pz-240,pz+240.1,4))
ee,nn,u,v=grid(x,z);rad=np.hypot(x-px,z-pz)
native=map_coordinates(valid.astype(np.float32),[v,u],order=1,mode='constant',cval=0)>.99999
Y4=map_coordinates(h,[v,u],order=1,mode='nearest')
# Independent older HMA source on same spatial samples, original registered
# vertical offset is not an absolute datum conversion or measured change.
u8=(ee-hg[0])/hg[1]-.5;v8=(nn-hg[3])/hg[5]-.5
Y8=map_coordinates(H8,[v8,u8],order=1,mode='nearest')
h8mask=map_coordinates(hv.astype(np.float32),[v8,u8],order=1,mode='constant',cval=0)>.99999
# Surface derivatives measured from their separate DEMs at common 12m
# resolution, removing high-frequency source differences for comparison.
G4=np.gradient(gaussian_filter(Y4,1.5),4);G8=np.gradient(gaussian_filter(Y8,1.5),4)
slope=np.hypot(G4[0],G4[1])
oc=(x/st+o-cc+win)/(2*win)*N-.5;orr=(z/st+o-rr+win)/(2*win)*N-.5
bare=map_coordinates(B.astype(float),[orr,oc],order=0,mode='constant',cval=0)>.5
held=map_coordinates((D[2]==5).astype(float),[orr,oc],order=0,mode='constant',cval=0)>.5
use=(rad<240)&(rad>20)&native&h8mask&bare&(slope>.5)&(slope<1.9)
assert use.sum()>1000
R4=(Y4[use]-np.median(Y4[use]));R8=(Y8[use]-np.median(Y8[use]))
# Geometry agreement is not modern accuracy; independent source dates differ.
dot=G4[0]*G8[0]+G4[1]*G8[1]+1
norm4=np.sqrt(1+G4[0]**2+G4[1]**2);norm8=np.sqrt(1+G8[0]**2+G8[1]**2);angle=np.degrees(np.arccos(np.clip(dot/norm4/norm8,-1,1)))
counts={'qualified_4m_scene_samples':int(use.sum()),'held_all_native_bare_same_class':int((use&held).sum()),'local_relief_2017_m':float(np.ptp(Y4[use])),'local_relief_HMA_m':float(np.ptp(Y8[use])),'relative_elevation_corr':float(np.corrcoef(R4,R8)[0,1]),'relative_elevation_median_abs_difference_m':float(np.median(abs(R4-R8))),'independent_common_bandwidth_normal_delta_median_deg':float(np.median(angle[use])),'independent_common_bandwidth_normal_delta_p95_deg':float(np.percentile(angle[use],95))}
assert counts['relative_elevation_corr']>.95 and counts['independent_common_bandwidth_normal_delta_median_deg']<10
# Candidate localized class support from training only, world-fixed optical
# mask retains 20m SCL posting, not measured fine stone boundaries.
# use native source at 4m and bounded class confidence, scene sampler data.
Bf=gaussian_filter(B.astype(float),1.,mode='nearest')
bn=map_coordinates(Bf,[orr,oc],order=1,mode='constant',cval=0)
def sm(a,b,x):
 t=np.clip((x-a)/(b-a),0,1);return t*t*(3-2*t)
# same slope gate as audit; avoid near camera/contact and all previous supports.
weight=sm(.43,.67,slope)*(1-sm(1.75,2.1,slope))*sm(.58,.90,bn)*native*h8mask*sm(20,38,rad)*(1-sm(202,240,rad))
# Shader uses fixed world-space mask; store normal components as
# triplanar axis weights computed from independently registered 4m source.
# Grayscale R weight; G,B encoded horizontal normal components; derive y.
NX=-G4[1]/norm4;NZ=-G4[0]/norm4
M=np.stack([weight,.5+.5*NX,.5+.5*NZ],-1)
raw=np.uint8(np.round(np.clip(M,0,1)*255)).tobytes()
atlas={'width':M.shape[1],'height':M.shape[0],'world_bounds':[float(x.min()-2),float(z.min()-2),float(x.max()+2),float(z.max()+2)],'sha256':hashlib.sha256(raw).hexdigest(),'b64':base64.b64encode(raw).decode(),'native_elevation_m':4,'optical_source_SCL_m':20,'raster_scene_spacing_m':4,'limit':'Weight is a coarse bare class + geographically measured slope interpretation, interpolated into virtual material scope; not measured sub-metre rock boundaries or current conditions.'}
(d/'cp039-cliff-mask.json').write_text(json.dumps(atlas,separators=(',',':'))+'\n')
# Genuine public 20m-scale CC0 photo scans; exact source and compact
# reproducible 512/256 derived maps. No local lithology.
sources=[]
for name,hash_,url in [('cp039-cliff05-disp.png','ff42aabd9538c79e6b433b4669c855f4101a7661faf2c2905cb011a1fd3c59ef','https://dl.polyhaven.org/file/ph-assets/Textures/png/1k/marble_cliff_05/marble_cliff_05_disp_1k.png'),('cp039-cliff05-diff.jpg','06d39eeb7243e5dd1aa8a5e2f4acb6e62fc3457ceb066bfa73743c977336baa4','https://dl.polyhaven.org/file/ph-assets/Textures/jpg/1k/marble_cliff_05/marble_cliff_05_diff_1k.jpg')]:
 f=p/name;assert hashlib.sha256(f.read_bytes()).hexdigest()==hash_;sources.append({'url':url,'bytes':f.stat().st_size,'sha256':hash_})
im=gdal.Open(str(p/'cp039-cliff05-disp.png'));H=im.GetRasterBand(1).ReadAsArray();assert H.shape==(1024,1024) and H.dtype==np.uint16
small=np.round(H.reshape(256,4,256,4).mean(axis=(1,3))).astype('<u2');heightfile=d/'cp039-cliff05-height256.u16';small.tofile(heightfile)
rgb=np.asarray(Image.open(p/'cp039-cliff05-diff.jpg').convert('RGB').resize((512,512),Image.Resampling.LANCZOS))
# Keep actual source relative luminance, not claim marble coloration here.
lum=np.uint8(np.round(rgb@np.array([.2126,.7152,.0722])));pix=np.repeat(lum[:,:,None],3,axis=2);raw=pix.tobytes()
tex={'width':512,'height':512,'b64':base64.b64encode(raw).decode(),'sha256':hashlib.sha256(raw).hexdigest(),'median_luminance':float(np.median(lum)/255.)}
(d/'cp039-cliff05-material.json').write_text(json.dumps(tex,separators=(',',':'))+'\n')
rep={'scope':'Measured dated 2017 broad geographic relief plus separate 2024 source-class evidence; fine generic material relief modeled only; no local lithology, current conditions, access, or real route.',
 'training_dates':['2024-10-28','2024-11-07'],'whole_held_date':'2024-11-17','source_geometry':['2017-03-23 Pleiades 4m','2002–2016 adjusted HMA stereo 8m'],'independent_source_agreement':counts,
 'material_source':{'name':'Marble Cliff 05','author':'Amal Kumar','license':'CC0 https://polyhaven.com/license','asset_page':'https://polyhaven.com/a/marble_cliff_05','generic_scan_width_m':20,'source':sources,'height_derived_sha256':hashlib.sha256(heightfile.read_bytes()).hexdigest(),'material_derived_sha256':tex['sha256'],'shape_amplitude_inferred':True},
 'support_atlas':{'sha256':atlas['sha256'],'size':[atlas['width'],atlas['height']],'max_weight':float(weight.max()),'supported_m2_approx':int((weight>.05).sum()*16),'strong_support_m2_approx':int((weight>.5).sum()*16)},
 'region_radius_m':240,'camera_near_exclusion_m':20}
(d/'cp039-source-report.json').write_text(json.dumps(rep,indent=2)+'\n');print(json.dumps(rep,indent=2),flush=True)
