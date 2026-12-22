"""Headless Blender render of the *read-back* GLB crop, no new layer geometry."""
import bpy, mathutils, math
from pathlib import Path
import os
vec=mathutils.Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
bpy.ops.import_scene.gltf(filepath=str(Path('figures/crossings.glb').resolve()))
blocks=list(bpy.context.scene.objects)
assert len(blocks)==98
lo=vec((9999.,)*3)
hi=-lo
for block in blocks:
    for v in block.bound_box:
        pos=block.matrix_world@vec(v)
        for j in range(3):
            lo[j]=min(lo[j],pos[j]);hi[j]=max(hi[j],pos[j])
center=(lo+hi)/2
print('Measured bounds of import',lo,hi)
assert max(abs(t-u) for t,u in zip(hi-lo,(6.,5.04,1.52)))<.001
for b in blocks:b.location-=center
scene.render.engine='CYCLES'
scene.cycles.samples=int(os.getenv('SAMPLES','128'))
scene.cycles.use_denoising=False
scene.cycles.max_bounces=5
scene.render.film_transparent=True
scene.view_settings.view_transform='AgX'
scene.view_settings.look='AgX - Medium High Contrast'
scene.world=bpy.data.worlds.new("Diffuse dome")
scene.world.use_nodes=True
back=scene.world.node_tree.nodes['Background']
back.inputs['Color'].default_value=(.65,.80,1,1)
back.inputs['Strength'].default_value=.45
def aim(obj):
    obj.rotation_euler=(-obj.location).to_track_quat('-Z','Y').to_euler()
def light(name,xyz,watts,size,col):
    data=bpy.data.lights.new(name,'AREA')
    data.energy=watts;data.shape='DISK';data.size=size;data.color=col
    o=bpy.data.objects.new(name,data)
    scene.collection.objects.link(o);o.location=vec(xyz);aim(o)
light('Key',(-3,-5,8),510,5,(1,.95,.87))
light('Fill',(6,-2,3),355,4,(.72,.85,1.0))
light('Edge',(-3,5,3),535,4,(1,.9,.78))
light('Below',(-1,-2,-5),195,5,(.7,1,1))
cam=bpy.data.cameras.new('Camera')
cam.type='ORTHO'
cam.ortho_scale=8.8
obj=bpy.data.objects.new('Camera',cam)
scene.collection.objects.link(obj)
scene.camera=obj
obj.location=vec((5.3,-8.1,6.4))
aim(obj)
scene.render.resolution_x=2048
scene.render.resolution_y=1536
scene.render.resolution_percentage=int(os.getenv('SIZE','78'))
scene.render.image_settings.file_format='PNG'
scene.render.image_settings.color_mode='RGBA'
scene.render.filepath=str(Path(os.getenv('PNG','figures/crop3d.png')).resolve())
bpy.ops.render.render(write_still=True)
