"""Blender 4.3. blender -b -t 7 -P scripts/render_depth.py -- /tmp/depth.json /tmp/plate.png 1680 56"""
import bpy, sys, json, math
from mathutils import Vector
args=sys.argv[sys.argv.index('--')+1:]
data=json.load(open(args[0]))
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.render.engine='CYCLES'
scene.cycles.samples=int(args[3])
scene.cycles.use_denoising=False
scene.cycles.max_bounces=3
scene.render.film_transparent=True
scene.render.resolution_x=int(args[2]);scene.render.resolution_y=int(args[2]) * 2 // 3
scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG'
scene.render.image_settings.color_mode='RGBA'
scene.view_settings.view_transform='AgX'
scene.view_settings.look='AgX - Medium High Contrast'
scene.world=bpy.data.worlds.new('Atelier')
scene.world.color=(.24,.29,.34)
def link(ob):
    scene.collection.objects.link(ob)
    return ob
def material(name,color,metal=.15,rough=.33):
    mat=bpy.data.materials.new(name);mat.use_nodes=True
    node=mat.node_tree.nodes.get('Principled BSDF')
    node.inputs['Base Color'].default_value=(*color,1)
    node.inputs['Metallic'].default_value=metal
    node.inputs['Roughness'].default_value=rough
    return mat
teal=material('Petrol',(.009,.071,.113),.24,.37)
rust=material('Fired copper',(.35,.081,.021),.35,.39)
gold=material('Pale brass',(.96,.54,.20),.6,.26)
cream=material('Ivory',(.98,.875,.652),.25,.29)
edge=material('Bronze',(.155,.058,.023),.55,.31)
navy=material('Ink',(.008,.026,.034),.1,.46)
h=data['height']
mesh=bpy.data.meshes.new('Relative depth')
mesh.from_pydata(data['verts'],[],data['faces'])
surface=link(bpy.data.objects.new('One support, two centres',mesh))
mesh.materials.append(teal);mesh.materials.append(rust)
mesh.polygons.foreach_set('material_index',data['owner'])
mesh.polygons.foreach_set('use_smooth',[True]*len(mesh.polygons))
mesh.update()
def line(name,points,z,radius,mat):
    cu=bpy.data.curves.new(name,'CURVE');cu.dimensions='3D'
    cu.bevel_resolution=2;cu.bevel_depth=radius
    spl=cu.splines.new('POLY');spl.points.add(len(points)-1)
    spl.points.foreach_set('co',[q for x,y in points for q in (x,y,z,1)])
    ob=link(bpy.data.objects.new(name,cu));cu.materials.append(mat)
for t,a in data['lines']:
    major=round(t*100)%20==0
    line('Radial contour',a,t*h+.007,.018 if major else .009,cream if major else gold)
for a in data['rim']:
    line('Support',a,0,.024,edge)
    line('Boundary',a,.022,.014,gold)
for i,(x,y) in enumerate(data['centres']):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48,ring_count=24,radius=.098,location=(x,y,h+.049))
    pin=bpy.context.object;pin.data.materials.append(cream)
    bpy.ops.object.shade_smooth()
    bpy.ops.mesh.primitive_torus_add(major_radius=.115,minor_radius=.021,location=(x,y,h-.015))
    bpy.context.object.data.materials.append(gold)
def aim(obj,pt=(0,0,.55)):
    obj.rotation_euler=(Vector(pt)-obj.location).to_track_quat('-Z','Y').to_euler()
def light(loc,w,size,color):
    lamp=bpy.data.lights.new('Softbox','AREA')
    lamp.energy=w;lamp.shape='DISK';lamp.size=size;lamp.color=color
    ob=link(bpy.data.objects.new('Softbox',lamp));ob.location=loc;aim(ob)
light((-4,-4,7),675,5,(1,.91,.81))
light((2,6,5),850,4,(1,.93,.82))
light((5,-1,3),190,3,(.73,.88,1))
cam=link(bpy.data.objects.new('Plate',bpy.data.cameras.new('Ortho')))
cam.data.type='ORTHO';cam.data.ortho_scale=8.61
cam.location=(-1.8,-11.5,8.8);aim(cam,(-.29,.03,.37))
scene.camera=cam
scene.render.filepath=args[1]
bpy.ops.render.render(write_still=True)
