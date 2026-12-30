#!/usr/bin/env python3
"""Standalone Cycles physical still pilot. Run Blender -b -t 2 -P this.py
-- --view 1 --samples 16. Exact CP054 source geometry, generic CC0 surfaces
and sky; no site photoreal claim, real-world access, or interactive runtime."""
from pathlib import Path
import json,math,hashlib,sys,time,resource
import numpy as np
import bpy
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
p=Path(__file__).resolve().parent;d=p/'data';a=d/'cp055-assets'
arg=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
def intval(key,default):
 return int(arg[arg.index(key)+1]) if key in arg else default
i=intval('--view',1);samples=intval('--samples',32);W=intval('--width',640);H=intval('--height',360)
assert 1<=i<=6 and 8<=samples<=64 and W<=1024 and H<=576
R=json.load(open(d/'cp055-physical-mesh-report.json'));M=json.load(open(d/'cp055-physical-material-report.json'));sha=lambda f:hashlib.file_digest(open(f,'rb'),'sha256').hexdigest()
assert sha(a/'physical-mesh.npz')==R['mesh_npz_sha256']
assert sha(a/'sky-camera-oriented.hdr')==M['camera_sky_sha256'] and sha(a/'sky-light-diffuse.hdr')==M['lighting_sky_sha256']
for k,h in M['material_assets'].items():assert sha(a/k)==h
N=np.load(a/'physical-mesh.npz');v=N['vertices'];f=N['faces'];norm=N['normals'];weights=N['weights'];scan=N['scan']
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
mesh=bpy.data.meshes.new('Exact CP054 dated source triangle subset')
mesh.vertices.add(len(v));mesh.vertices.foreach_set('co',np.ascontiguousarray(v.ravel()))
mesh.loops.add(f.size);mesh.loops.foreach_set('vertex_index',np.ascontiguousarray(f.ravel()))
mesh.polygons.add(len(f));mesh.polygons.foreach_set('loop_start',np.arange(0,f.size,3,dtype=np.int32));mesh.polygons.foreach_set('loop_total',np.full(len(f),3,dtype=np.int32))
mesh.update(calc_edges=True);assert not mesh.validate(verbose=False)
check=np.empty(v.size,np.float32);mesh.vertices.foreach_get('co',check);assert np.array_equal(check,v.ravel())
checkf=np.empty(f.size,np.int32);mesh.loops.foreach_get('vertex_index',checkf);assert np.array_equal(checkf,f.ravel())
mesh.polygons.foreach_set('use_smooth',np.ones(len(f),np.bool_))
mesh.normals_split_custom_set_from_vertices(norm.tolist())
for name,values in [('TerrainWeights',weights),('ScanColor',scan)]:
 col=mesh.color_attributes.new(name=name,type='FLOAT_COLOR',domain='POINT');col.data.foreach_set('color',np.ascontiguousarray(values.ravel()))
obj=bpy.data.objects.new('Source terrain and original modeled surfaces',mesh);scene.collection.objects.link(obj)
# True world-scale texture coordinate in local meters, no rescaled geometry.
mat=bpy.data.materials.new('Generic scanned physical PBR surface, dated broad source weights');mat.use_nodes=True;mesh.materials.append(mat)
n=mat.node_tree.nodes;l=mat.node_tree.links;n.clear()
def node(name,label=None):
 q=n.new(name)
 if label:q.label=label
 return q
def link(x,y):l.new(x,y)
def im(name,noncolor=False):
 q=bpy.data.images.load(str(a/name),check_existing=True)
 if noncolor:q.colorspace_settings.name='Non-Color'
 return q
tex=node('ShaderNodeTexCoord');co=tex.outputs['Object']
def scaled(co,s):
 q=node('ShaderNodeVectorMath');q.operation='SCALE';link(co,q.inputs[0]);q.inputs['Scale'].default_value=s;return q.outputs['Vector']
# World-fixed second texture phase, same color/height/rough blend.
rotate=node('ShaderNodeVectorRotate');rotate.rotation_type='AXIS_ANGLE';rotate.inputs['Axis'].default_value=(0,0,1);rotate.inputs['Angle'].default_value=math.radians(37);link(co,rotate.inputs['Vector'])
shift=node('ShaderNodeVectorMath');shift.operation='ADD';link(rotate.outputs['Vector'],shift.inputs[0]);shift.inputs[1].default_value=(4.6,11.3,2.1)
noise=node('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=.08;noise.inputs['Detail'].default_value=2.;link(co,noise.inputs['Vector'])
blend=node('ShaderNodeValToRGB');blend.color_ramp.elements[0].position=.25;blend.color_ramp.elements[1].position=.75;link(noise.outputs['Fac'],blend.inputs[0]);phase=blend.outputs['Color']
def texmap(file,width,noncolor=False,two=True):
 img=im(file,noncolor);t1=node('ShaderNodeTexImage');t1.image=img;t1.projection='BOX';t1.projection_blend=.18;t1.extension='REPEAT';link(scaled(co,1/width),t1.inputs['Vector'])
 if not two:return t1.outputs['Color']
 t2=node('ShaderNodeTexImage');t2.image=img;t2.projection='BOX';t2.projection_blend=.18;t2.extension='REPEAT';link(scaled(shift.outputs['Vector'],1/width),t2.inputs['Vector'])
 q=node('ShaderNodeMixRGB');q.blend_type='MIX';link(phase,q.inputs[0]);link(t1.outputs['Color'],q.inputs[1]);link(t2.outputs['Color'],q.inputs[2]);return q.outputs[0]
def principled(name,col,rough,ior=1.45,bump=None):
 q=node('ShaderNodeBsdfPrincipled',name);link(col,q.inputs['Base Color'])
 if isinstance(rough,(int,float)):q.inputs['Roughness'].default_value=rough
 else:link(rough,q.inputs['Roughness'])
 q.inputs['IOR'].default_value=ior
 if bump:link(bump,q.inputs['Normal'])
 return q
def bump(file,width,dist):
 b=node('ShaderNodeBump');b.inputs['Strength'].default_value=.72;b.inputs['Distance'].default_value=dist;link(texmap(file,width,True),b.inputs['Height']);return b.outputs['Normal']
# Snow diffuse scan used as normalized relative diffuse, because generic
# scan is not local absolute snow reflectance. No geometric displacement.
snowtex=texmap('snow-diffuse.jpg',2)
mul=node('ShaderNodeMixRGB');mul.blend_type='MULTIPLY';mul.inputs[0].default_value=1.;mul.inputs[2].default_value=(1.75,1.75,1.75,1);mul.use_clamp=True;link(snowtex,mul.inputs[1])
snow=principled('Generic snow 2m scan',mul.outputs[0],.82,1.31,bump('snow-height16.png',2,.018));snow.inputs['Specular IOR Level'].default_value=.26
if 'Subsurface Weight' in snow.inputs:snow.inputs['Subsurface Weight'].default_value=.025
if 'Subsurface Scale' in snow.inputs:snow.inputs['Subsurface Scale'].default_value=.002
grit=principled('Generic gravel 1.5m physical scan',texmap('grit-color.png',1.5),texmap('grit-rough.png',1.5,True),1.46,bump('grit-height.png',1.5,.04))
cliffL=texmap('cliff-luma.png',8.1,True,False);ramp=node('ShaderNodeValToRGB');ramp.color_ramp.elements[0].position=.20;ramp.color_ramp.elements[0].color=(.075,.068,.061,1);ramp.color_ramp.elements[1].position=.80;ramp.color_ramp.elements[1].color=(.28,.25,.22,1);link(cliffL,ramp.inputs[0])
cliff=principled('Generic weathered cliff relative luminance',ramp.outputs[0],.86,1.47)
att=node('ShaderNodeVertexColor');att.layer_name='TerrainWeights';sep=node('ShaderNodeSeparateColor');link(att.outputs['Color'],sep.inputs['Color'])
# normalized cliff fraction among nonsnow, then snow fraction.
ad=node('ShaderNodeMath');ad.operation='ADD';link(sep.outputs['Green'],ad.inputs[0]);link(sep.outputs['Blue'],ad.inputs[1]);safe=node('ShaderNodeMath');safe.operation='MAXIMUM';link(ad.outputs[0],safe.inputs[0]);safe.inputs[1].default_value=.0001
ratio=node('ShaderNodeMath');ratio.operation='DIVIDE';link(sep.outputs['Blue'],ratio.inputs[0]);link(safe.outputs[0],ratio.inputs[1])
def shader_mix(f,s1,s2):
 q=node('ShaderNodeMixShader');link(f,q.inputs[0]);link(s1,q.inputs[1]);link(s2,q.inputs[2]);return q.outputs[0]
stone=shader_mix(ratio.outputs[0],grit.outputs[0],cliff.outputs[0]);# Near mapped older debris only, retain broad fractional snow via a 
# generic scan-height percentile mask. Both phase textures aligned with
# actual generic grit color and bump, no generated geometry.
coverage_report=json.load(open(d/'cp055-material-separation-report.json'))
assert sha(a/'grit-height-rank.png')==coverage_report['rank_png_sha256'] and sha(a/'grit-snow-coverage-lut.png')==coverage_report['coverage_lut_sha256']
rank=texmap('grit-height-rank.png',1.5,True)
uvrank=node('ShaderNodeCombineXYZ');link(sep.outputs['Red'],uvrank.inputs['X']);link(phase,uvrank.inputs['Y'])
lut=node('ShaderNodeTexImage');lut.image=im('grit-snow-coverage-lut.png',True);lut.extension='EXTEND';lut.interpolation='Linear';link(uvrank.outputs['Vector'],lut.inputs['Vector'])
delta=node('ShaderNodeMath');delta.operation='SUBTRACT';link(lut.outputs['Color'],delta.inputs[0]);link(rank,delta.inputs[1])
patch=node('ShaderNodeMapRange');patch.clamp=True;patch.interpolation_type='SMOOTHERSTEP';patch.inputs['From Min'].default_value=-.04;patch.inputs['From Max'].default_value=.04;link(delta.outputs[0],patch.inputs['Value'])
dist=node('ShaderNodeVectorMath');dist.operation='LENGTH';link(co,dist.inputs[0])
fade=node('ShaderNodeMapRange');fade.clamp=True;fade.interpolation_type='SMOOTHSTEP';fade.inputs['From Min'].default_value=80;fade.inputs['From Max'].default_value=200;fade.inputs['To Min'].default_value=1;fade.inputs['To Max'].default_value=0;link(dist.outputs['Value'],fade.inputs['Value'])
scope=node('ShaderNodeMath');scope.operation='MULTIPLY';link(fade.outputs['Result'],scope.inputs[0]);link(att.outputs['Alpha'],scope.inputs[1])
cov=node('ShaderNodeMixRGB');cov.blend_type='MIX';link(scope.outputs[0],cov.inputs[0]);link(sep.outputs['Red'],cov.inputs[1]);link(patch.outputs['Result'],cov.inputs[2])
ground=shader_mix(cov.outputs[0],stone,snow.outputs[0])
scanatt=node('ShaderNodeVertexColor');scanatt.layer_name='ScanColor';scanmat=principled('Original generic scan vertex colors',scanatt.outputs['Color'],.84,1.46);surface=shader_mix(scanatt.outputs['Alpha'],ground,scanmat.outputs[0]);output=node('ShaderNodeOutputMaterial');link(surface,output.inputs['Surface'])
# Actual generic source radiance, camera/lighting branches and independent
# source-integrated directional daylight. Never double count solar disc.
world=bpy.data.worlds.new('Generic licensed pure sky radiance');scene.world=world;world.use_nodes=True;wn=world.node_tree.nodes;wl=world.node_tree.links;wn.clear()
def background(file):
 E=wn.new('ShaderNodeTexEnvironment');E.image=bpy.data.images.load(str(a/file));E.projection='EQUIRECTANGULAR'
 B=wn.new('ShaderNodeBackground');B.inputs['Strength'].default_value=1.;wl.new(E.outputs['Color'],B.inputs['Color']);return B
diff=background('sky-light-diffuse.hdr');full=background('sky-camera-oriented.hdr');lp=wn.new('ShaderNodeLightPath');wm=wn.new('ShaderNodeMixShader');wl.new(lp.outputs['Is Camera Ray'],wm.inputs[0]);wl.new(diff.outputs[0],wm.inputs[1]);wl.new(full.outputs[0],wm.inputs[2]);wo=wn.new('ShaderNodeOutputWorld');wl.new(wm.outputs[0],wo.inputs['Surface'])
sunD=bpy.data.lights.new('Generic measured-source-integrated directional daylight','SUN');rgb=np.array(M['directional_solar_rgb']);sunD.energy=float(rgb.max());sunD.color=tuple(rgb/rgb.max());sunD.angle=M['generic_sun_angular_diameter_rad'];sun=bpy.data.objects.new('Generic source sun',sunD);scene.collection.objects.link(sun);S=Vector(R['blender_generic_sun_direction']);sun.rotation_euler=(-S).to_track_quat('-Z','Y').to_euler()
# Frozen native actual eye/yaw/pitch and effective FOV.
view=R['camera_views'][i-1];origin=np.array(R['origin_world_east_up_south']);raw=np.array([view['x'],view['eye'],view['z']])-origin
camD=bpy.data.cameras.new('Fixed CP054 physical camera');cam=bpy.data.objects.new('Fixed CP054 physical camera',camD);scene.collection.objects.link(cam)
cam.location=(raw[0],-raw[2],raw[1]);yaw,pitch=view['yaw'],view['pitch'];F=Vector((math.sin(yaw)*math.cos(pitch),math.cos(yaw)*math.cos(pitch),math.sin(pitch)));cam.rotation_euler=F.to_track_quat('-Z','Y').to_euler();scene.camera=cam
camD.sensor_fit='VERTICAL';camD.sensor_height=24.;camD.lens=24/(2*math.tan(math.radians(view['vfov'])*.5));camD.clip_start=.05;camD.clip_end=20000.
scene.render.resolution_x=W;scene.render.resolution_y=H;scene.render.resolution_percentage=100;scene.render.pixel_aspect_x=scene.render.pixel_aspect_y=1
bpy.context.view_layer.update()
r=F.cross(Vector((0,0,1))).normalized();u=r.cross(F).normalized();T=math.tan(math.radians(view['vfov'])*.5)
tests={}
for label,point,target in [('center',cam.location+F*10,(.5,.5)),('upper',cam.location+F*10+u*10*T,(.5,1.)),('right',cam.location+F*10+r*10*T*W/H,(1.,.5))]:
 q=world_to_camera_view(scene,cam,point);tests[label]=[float(q.x),float(q.y)];assert abs(q.x-target[0])<1e-4 and abs(q.y-target[1])<1e-4,(label,q,target)
scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=samples;scene.cycles.use_denoising=False;scene.cycles.use_adaptive_sampling=False;scene.cycles.max_bounces=5;scene.cycles.diffuse_bounces=3;scene.cycles.glossy_bounces=2;scene.cycles.transmission_bounces=1
scene.render.threads_mode='FIXED';scene.render.threads=2;scene.view_settings.view_transform='AgX';scene.view_settings.exposure=0.;scene.view_settings.gamma=1.;scene.render.image_settings.file_format='PNG';scene.render.image_settings.color_mode='RGB';scene.render.film_transparent=False
out=p/f'cp055-corrected-pathtrace-view-{i}.png';scene.render.filepath=str(out)
report=dict(scope='Actual separate physically path-traced generic daylight study, CP054 exact mesh and virtual eye. Not local site photograph, real route, current conditions, browser or real-time performance.',blender_version=bpy.app.version_string,camera=view,resolution=[W,H],samples=samples,threads=2,denoising=False,geometry_vertices=len(v),geometry_triangles=len(f),mesh_validation_repairs=0,mesh_coordinates_exact=True,mesh_topology_exact=True,camera_projection_tests=tests,sun_direction=list(S),sun_energy=sunD.energy,world_radiance_hashes=[M['camera_sky_sha256'],M['lighting_sky_sha256']],elapsed_s=None)
(d/f'cp055-corrected-pathtrace-view-{i}-preflight.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2),flush=True)
start=time.monotonic();bpy.ops.render.render(write_still=True);report['elapsed_s']=time.monotonic()-start;report['process_max_rss_KiB']=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss;report['actual_png_sha256']=sha(out)
(d/f'cp055-corrected-pathtrace-view-{i}-actual-report.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2),flush=True)
