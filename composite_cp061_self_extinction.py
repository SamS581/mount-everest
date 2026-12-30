#!/usr/bin/env /usr/bin/python3
"""One controlled same-density light-volume diagnostic, offline only."""
from pathlib import Path
import json
p=Path(__file__).parent;s=(p/'composite_cp061_clouds.py').read_text()
s=s.replace("records=[]\nfor i,j in enumerate(cfg['fixed_views_zero_based'],1):","records=[]\nfor i,j in enumerate(cfg['fixed_views_zero_based'],1):\n if i not in [1,5]:continue")
old='''   top=smooth(.05,.90,v);light=.68+.32*top
   color=np.array(cfg['generic_cloud_scattering_linear_rgb'])[None,:]*light[:,None]'''
new='''   top=smooth(.05,.90,v);light=.68+.32*top
   # Exact same observer opacity. Approximate multiple scattering by diffuse
   # floor and reduced direct extinction; actual six independent solar-density
   # taps in the same world-fixed bounded volume reveal structure.
   pos=(opacity*trans[J])>1e-5
   C=P[pos];aa=alt[pos];sun=np.array(cfg['sun_vector_original'])
   ds=np.maximum(0,(cfg['max_top_m']-aa)/sun[1])/6.;tau=np.zeros(len(C))
   for l in range(6):
    Q=C+((l+.5)*ds)[:,None]*sun[None,:]
    A=Q[:,1]+5000+(Q[:,0]**2+Q[:,2]**2)/(2*R0)
    den,_=cloud(Q[:,0],Q[:,2],A)
    den*=1-smooth(*cfg['far_fade_m'],np.hypot(Q[:,0],Q[:,2]))
    tau+=cfg['density_extinction_per_m']*den*ds/3.
   light[pos]=.52+.48*np.exp(-tau)
   color=np.array(cfg['generic_cloud_scattering_linear_rgb'])[None,:]*light[:,None]'''
assert old in s;s=s.replace(old,new)
s=s.replace('cp061-offline-cloud-view-','cp061-self-extinction-view-').replace('cp061-offline-opacity-view-','cp061-self-extinction-opacity-view-').replace('cp061-offline-cloud-actual.json','cp061-self-extinction-actual.json')
exec(compile(s,'<CP061 bounded directional cloud self-extinction>','exec'),{'__file__':str(p/'composite_cp061_clouds.py')})
for i in [1,5]:
 a=p/f'cp061-offline-opacity-view-{i}.png';b=p/f'cp061-self-extinction-opacity-view-{i}.png';assert a.read_bytes()==b.read_bytes(),i
r=json.load(open(p/'data/cp061-self-extinction-actual.json'));r.update(scope='One CP061 controlled offline light correction, observer opacity exactly unchanged; not new native terrain renderer or local weather.',original_opacity_pngs_bit_identical=True,lighting_design=json.load(open(p/'data/cp061-self-extinction-design.json')));(p/'data/cp061-self-extinction-actual.json').write_text(json.dumps(r,indent=2))
