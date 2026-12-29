#!/usr/bin/env python3
"""Build separate, self-contained historic scenic viewer from proven mesh.
Run build_cp016_historic_mesh.py fine and selected build_portable.py first.
No network, current selected everest.html is not modified."""
import base64,gzip,json,re,hashlib
from pathlib import Path
root=Path(__file__).parent
t=(root/'historic-1984-template.html').read_text();src=(root/'everest.html').read_text();mat=re.search(r'<script id="material-data" type="application/json">(.*?)</script>',src,re.S).group(1)
materials=json.loads(mat);dummy={'width':1,'height':1,'b64':'AAAA'}
for k in ('satellite','mountainMaterial'):
 materials[k]={'mask':dummy,'tint':dummy}
materials['localSnow']=dummy
materials['cliff']={**dummy,'median_luminance':materials['cliff']['median_luminance']}
materials['westVista']={k:dummy for k in ('mask','tint','shadow')}
materials['grit']={k:dummy for k in ('color','normal','aux')}
materials['glacierContext']=dummy
materials={k:materials[k] for k in ('snow_02','rocks_ground_01','satellite','mountainMaterial','localSnow','cliff','westVista','grit','glacierContext')}
mat=json.dumps(materials,separators=(',',':'))
lod=json.loads((root/'data/lod-report.json').read_text());a=json.loads((root/'data/historic-terrain-study.json').read_text());cam=json.loads((root/'cp016-fine-camera.json').read_text());rep=json.loads((root/'cp016-fine-mesh-report.json').read_text())
v=(root/'cp016-fine-vb.bin').read_bytes();i=(root/'cp016-fine-idx.bin').read_bytes();sh=gzip.decompress(base64.b64decode(json.loads((root/'data/historic-contact-shadow.json').read_text())['b64_gzip']))
assert hashlib.sha256(v+i).hexdigest()==rep['geometry_sha256']
def pack(b):return base64.b64encode(gzip.compress(b,compresslevel=4,mtime=0)).decode()
d={k:a[k] for k in ('R0','R1','C0','C1','sub','width','height')}
d.update({'sourceStep':lod['step_m'],'origin':lod['origin_px'],'sun_east_up_south':lod['sun_east_up_south'],'geometry':{'vertices':pack(v),'indices':pack(i),'vertexCount':rep['vertex_count'],'triangleCount':rep['triangles'],'sha256':rep['geometry_sha256']},'shadow':pack(sh),'shadowN':cam['shadowN'],'points':cam['points'],'views':[cam['historic'][0],cam['historic'][2]]})
loader=r"""
async function buildHistoric(D){
 const unpack=async x=>{const b=Uint8Array.from(atob(x),c=>c.charCodeAt(0));return await new Response(new Blob([b]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();};
 const vb=new Float32Array(await unpack(D.geometry.vertices)),idx=new Uint32Array(await unpack(D.geometry.indices)),shadowPixels=new Uint8Array(await unpack(D.shadow));
 if(vb.length!==D.geometry.vertexCount*8||idx.length!==D.geometry.triangleCount*3||shadowPixels.length!==D.shadowN*D.shadowN*4*2)throw Error('Historic mesh payload failed size verification');
 let lo=Infinity,hi=-Infinity,peak=0;for(let k=0;k<vb.length;k+=8){const y=vb[k+1];if(y>hi){hi=y;peak=k/8;}lo=Math.min(lo,y);}
 const sample=(x,z)=>{let u=Math.max(0,Math.min(D.width-1,(x/D.sourceStep+D.origin-D.C0)*D.sub)),v=Math.max(0,Math.min(D.height-1,(z/D.sourceStep+D.origin-D.R0)*D.sub)),c=Math.min(Math.floor(u),D.width-2),r=Math.min(Math.floor(v),D.height-2),f=u-c,g=v-r,k=(r*D.width+c)*8,a=vb[k+1],b=vb[k+9],y=vb[k+D.width*8+1],d=vb[k+D.width*8+9];return f+g<=1?a+(b-a)*f+(y-a)*g:d+(y-d)*(1-f)+(b-d)*(1-g)};
 return {vb,idx,sample,movementSample:sample,lo,hi,peak,step:D.sourceStep,meshStep:D.sourceStep/D.sub,vertexCount:D.geometry.vertexCount,triangleCount:D.geometry.triangleCount,extent:1020*D.sourceStep,shadowPixels,shadowN:D.shadowN,patches:D.points.map(([cx,cz])=>({cx,cz}))}
}
"""
t=t.replace('Everest | regional terrain pilot','Everest | historical 1984 terrain study').replace('EVEREST · REGIONAL TERRAIN PREVIEW','EVEREST · 1984 TERRAIN STUDY').replace('Drag to look · WASD to move · 1–5 viewpoints','Drag to look · WASD for virtual movement · 1–2 views')
t=re.sub(r'<div id="views".*?</div>','<div id="views" aria-label="Scenic virtual views"><button data-v="0" aria-label="View one">1</button><button data-v="1" aria-label="View two">2</button></div>',t,count=1)
credits='<details id="credits"><summary>About this historical scene</summary><p>Optional experimental historic 1984 elevation study, not the present-day terrain. Owen King, <a href="https://doi.org/10.5281/zenodo.7529395">Digital Elevation Model generated from 1984 aerial photographs over the Western Cwm of Mt Everest, v2</a>, CC BY 4.0. Bradford Washburn aerial survey; adapted via resampling, masked invalid points, empirical offset and a blended modern broad geographic context. 2m source, 4.218m mesh interval, not fine survey certainty. Generic inferred snow, rock, sky and lighting, no historical color claim. Virtual views are not a climbable site, route or expedition guide.</p><p>Broad context: Mapzen Terrarium, USGS SRTM/GMTED2010. Produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved. The organisations in charge of the Copernicus programme by law or by delegation do not incur any liability for any use of the Copernicus WorldDEM-30. Generic CC0 Poly Haven snow/rock scans (Rob Tuytel et al.).</p></details>'
t=re.sub(r'<details id="credits".*?</details>',credits,t,count=1,flags=re.S)
t=t.replace('MESH_LOD_PLACEHOLDER',loader).replace("'use strict';","'use strict';\n(async()=>{").replace('mesh=buildTerrainLOD(dem)','mesh=await buildHistoric(dem)')
a0=t.index('const points=[[178,174]');a1=t.index('function draw(){',a0)
t=t[:a0]+"""const points=dem.views.map(v=>[v.x,v.z]);
let viewIndex=0,x,z,yaw,pitch,center,frames=0,eye=0,drag=false,last=[0,0],keys=new Set();
function select(i){viewIndex=i;center=points[i];[x,z]=center;yaw=dem.views[i].yaw;pitch=dem.views[i].pitch;eye=sample(x,z)+eyeHeight;draw();}
"""+t[a1:]
t=t.replace('viewIndex===3?vista.photo_vfov_deg:50','dem.views[viewIndex].vfov').replace('viewIndex===3?materials.westVista.sun_east_up_south:sun','sun').replace('viewIndex===3?1:0','0').replace('viewIndex===4?1:0','0').replace('G.uniform1f(tu.MountainStrength,1)','G.uniform1f(tu.MountainStrength,0)').replace('G.uniform1f(tu.SourceStrength,1)','G.uniform1f(tu.SourceStrength,0)').replace('/^[12345]$/','/^[12]$/').replace(')<90&&',')<20&&').replace("select(3);setTimeout","select(0);setTimeout").replace('central_step_m:step','central_step_m:mesh.meshStep').replace('} catch(e){onError(e);}','} catch(e){onError(e);}\n})();')
t=t.replace('TERRAIN_JSON_PLACEHOLDER',json.dumps(d,separators=(',',':'))).replace('MATERIAL_JSON_PLACEHOLDER',mat)
(root/'everest-historic-1984.html').write_text(t)
check=json.loads(re.search(r'<script id="terrain-data" type="application/json">(.*?)</script>',t,re.S).group(1))
assert gzip.decompress(base64.b64decode(check['geometry']['vertices']))==v and gzip.decompress(base64.b64decode(check['geometry']['indices']))==i and gzip.decompress(base64.b64decode(check['shadow']))==sh
print('Historic optional offline HTML bytes',len(t.encode()),'exact geometry',rep['geometry_sha256'])
