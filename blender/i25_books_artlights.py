"""Issue #25: 'book textures missing' + 'all the paintings need an individual light source pointed at them'.
 - Poly Haven book materials composite the cover through a node group glTF can't carry (UE got the
   masks). Each is simplified to its cover image on the 'cover' UV map, satin roughness.
 - A small warm spotlight per painting, 1.1 m out and 0.8 m above the canvas centre, aimed at it.
Re-runnable."""
import bpy, math
from mathutils import Vector
ROOT='/media/rhy/data/OpenAirShipsBlender/'
nb=0
for m in bpy.data.materials:
    if not m.use_nodes or not any(n.type=='GROUP' and ('Book Cover' in n.name or (n.node_tree and 'over' in n.node_tree.name.lower())) for n in m.node_tree.nodes): continue
    cov=[n for n in m.node_tree.nodes if n.type=='TEX_IMAGE' and n.image and 'cover' in n.image.name and 'mask' not in n.image.name]
    if not cov: continue
    img=cov[0].image
    nt=m.node_tree; nt.nodes.clear()
    out=nt.nodes.new('ShaderNodeOutputMaterial'); b=nt.nodes.new('ShaderNodeBsdfPrincipled')
    uv=nt.nodes.new('ShaderNodeUVMap'); uv.uv_map='cover'
    t=nt.nodes.new('ShaderNodeTexImage'); t.image=img
    nt.links.new(uv.outputs['UV'],t.inputs['Vector']); nt.links.new(t.outputs['Color'],b.inputs['Base Color'])
    b.inputs['Roughness'].default_value=0.55
    nt.links.new(b.outputs['BSDF'],out.inputs['Surface']); nb+=1
# art lights
col=bpy.data.collections.get('05 - Lighting')
for o in [o for o in bpy.data.objects if o.name.startswith('Art Light - ')]: bpy.data.objects.remove(o,do_unlink=True)
na=0
for o in [o for o in bpy.data.objects if o.name.startswith('Art on Pipe Wall - ') and o.type=='MESH']:
    mw=o.matrix_world
    img={i for i,mm in enumerate(o.data.materials) if mm and mm.use_nodes and any(n.type=='TEX_IMAGE' and n.image for n in mm.node_tree.nodes)}
    polys=[p for p in o.data.polygons if p.material_index in img] or list(o.data.polygons)
    big=max(polys,key=lambda p:p.area)
    n=(mw.to_3x3()@big.normal); n.z=0; n.normalize()
    V=[mw@o.data.vertices[i].co for p in polys for i in p.vertices]; c=sum(V,Vector())/len(V)
    pos=c+n*1.1+Vector((0,0,0.8))
    ld=bpy.data.lights.new('Art Light - '+o.name[19:],'SPOT'); ld.energy=35; ld.color=(1.0,0.9,0.78)
    ld.spot_size=math.radians(55); ld.spot_blend=0.6; ld.shadow_soft_size=0.05
    lo=bpy.data.objects.new('Art Light - '+o.name[19:],ld); lo.location=pos
    lo.rotation_euler=(c-pos).to_track_quat('-Z','Y').to_euler()
    col.objects.link(lo); na+=1
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('I25B2 books',nb,'art lights',na)
