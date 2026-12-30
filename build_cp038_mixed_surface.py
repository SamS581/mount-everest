#!/usr/bin/env /usr/bin/python3
"""CP037 conforming surface method with a qualified coarse observed class
boundary, separate generic lithic/snow scans, and same-model virtual contacts.
Never treats two-date optical classes as measured 2017 surface or real access.
"""
from pathlib import Path
p=Path(__file__).parent;s=(p/'build_cp037_snow_skin.py').read_text()
# Keep physical collision/height/normal/shadow methodology and source
# support guard identical. Input CP037 is immutable, output independent.
s=s.replace('cp034-pleiades-vb.bin','cp037-snow-vb.bin').replace('cp034-pleiades-idx.bin','cp037-snow-idx.bin').replace('cp034-pleiades-color.bin','cp037-snow-color.bin').replace("d/'cp034-mesh-report.json'","d/'cp037-snow-skin-report.json'").replace("['mesh_hashes'][k]","['hashes'][k]").replace("d/'cp036-scenic-vista.json'","d/'cp038-region-report.json'")
s=s.replace("p/f'cp037-snow-{k}.bin'","p/f'cp038-mixed-{k}.bin'").replace("d/'cp037-snow-skin-report.json').write_text","d/'cp038-mixed-surface-report.json').write_text")
# Exact genuine physical 1.5m generic rock scan and same 2m snow scan.
a=s.index('def height(x,z):');b=s.index('# Displacement skin',a)
s=s[:a]+'''
import base64
atlas=json.load(open(d/'cp038-transition-mask.json'));class_data=np.frombuffer(base64.b64decode(atlas['b64']),np.uint8).reshape(atlas['height'],atlas['width'],3).astype(np.float32)/255.
assert hashlib.sha256(base64.b64decode(atlas['b64'])).hexdigest()==atlas['sha256']
G=json.load(open(d/'grit-material.json'));raw=base64.b64decode(G['height']['b64']);assert hashlib.sha256(raw).hexdigest()==G['height']['sha256'];rock=np.frombuffer(raw,np.uint8).reshape(G['height']['height'],G['height']['width']).astype(np.float32)/255.
rock=gaussian_filter(rock,2.5,mode='wrap')
X0,Z0,X1,Z1=atlas['bounds_world_m']
def cls(x,z):
 u=(x-X0)/(X1-X0)*atlas['width']-.5;v=(z-Z0)/(Z1-Z0)*atlas['height']-.5
 f=map_coordinates(class_data[:,:,0],[v,u],order=1,mode='nearest')
 k=map_coordinates(class_data[:,:,1],[v,u],order=1,mode='constant',cval=0)
 return smooth(.24,.76,f),k
def height(x,z):
 r=np.hypot(x-px,z-pz);X=x-px;Z=z-pz
 fraction,confidence=cls(x,z)
 weight=(1-smooth(70,128,r))*support(x,z)*smooth(.2,.8,confidence)
 blend=smooth(.25,.75,sample(wide,X,Z,27.,.29,.23,.15))
 fine2=(1-blend)*sample(fine,X,Z,2.,.2,.12,.82)+blend*sample(fine,X,Z,2.,1.093,.76,.37)
 meso=sample(medium,X,Z,9.5,.57,.34,.61)
 macro=sample(wide,X,Z,24.,-.43,.79,.14)
 snowDh=.14*(fine2-.5)*(1-smooth(22,42,r))+.32*(meso-.5)+.42*(macro-.5)
 # 0.062m inferred amplitude for genuine CC0 1.5m lithic material,
 # nonperiodic rotation matching candidate shader's generic material logic.
 # Same integer hash and smooth interpolation as selected GLSL.
 gx=X*.237+4.;gz=Z*.211-6.;ix=np.floor(gx).astype(np.int64);iz=np.floor(gz).astype(np.int64)
 ux=gx-ix;uz=gz-iz;ux=ux*ux*(3-2*ux);uz=uz*uz*(3-2*uz)
 def hash_(a,b):
  q=(a.astype(np.uint32)*np.uint32(0x1f123bb5))^(b.astype(np.uint32)*np.uint32(0x5f356495))
  q=(q^(q>>np.uint32(15)))*np.uint32(0x2c1b3c6d)
  return (q^(q>>np.uint32(12))).astype(np.float64)/4294967295.
 rockBlend=smooth(.25,.75,(1-uz)*((1-ux)*hash_(ix,iz)+ux*hash_(ix+1,iz))+uz*((1-ux)*hash_(ix,iz+1)+ux*hash_(ix+1,iz+1)))
 rot=-.6435011088
 q1=sample(rock,X,Z,1.5,0.,.0,.0);q2=sample(rock,X,Z,1.5,rot,.37,.23)
 rockDh=.062*((1-rockBlend)*q1+rockBlend*q2-.5)*(1-smooth(21,42,r))
 # Snow and rock share the same conforming skin rather than stacked sheets.
 return (weight*((1-fraction)*rockDh+fraction*snowDh)).astype(np.float32),weight
'''+s[b:]
s=s.replace('<102)&mask','<148)&mask').replace('1.04*smooth(36,64,r)','1.80*smooth(36,105,r)').replace("'bounds_radius_m':83","'bounds_radius_m':128")
s=s.replace("scene['virtual_motion']['samples']","scene['virtual_contact_samples']")
s=s.replace("'scope':'Modeled virtual scenic snow skin on exact native March2017 source geometry; no ground/snow survey, actual route or current conditions.'","'scope':'Modeled mixed snow/stone skin over dated terrain with separate 2024 optical source class interpretation; no fine material survey, real route or current conditions.'")
s=s.replace("'scan':'CC0 Snow02 actual 2m generic scan; broad fields 9.5m and 24m inferred scaled analogues. Amplitudes 0.14,0.36,0.56m normalized weights are modeling values, not measured thickness.'","'scan':'CC0 Snow02 actual 2m generic scan, Rock Ground actual 1.5m generic scan; inferred broad snow fields and 0.062m lithic amplitude, not measured site thickness.'")
assert "p/f'cp038-mixed-{k}.bin'" in s and "cp038-mixed-surface-report.json" in s
exec(compile(s,'<CP038 continuous qualified material relief>', 'exec'),{'__file__':str(p/'build_cp037_snow_skin.py')})
