"""Frameless glass balustrade on the main deck round the new stairwell openings (outer arc and
the closed low end; the arrival end stays open)."""
import bpy, math, sys
ROOT='/media/rhy/data/OpenAirShipsBlender/'; sys.path.insert(0,ROOT); import interior_lib as L
MF=-12.209; R1=9.60; R0=8.12
SECT=[(61.0,122.2),(241.0,302.2)]
glass=bpy.data.materials.get('Stairwell - Balustrade Glass') or bpy.data.materials.new('Stairwell - Balustrade Glass')
glass.use_nodes=True; b=glass.node_tree.nodes.get('Principled BSDF')
b.inputs['Base Color'].default_value=(0.9,0.95,0.95,1); b.inputs['Roughness'].default_value=0.02
if 'Transmission Weight' in b.inputs: b.inputs['Transmission Weight'].default_value=1.0
glass.diffuse_color=(0.85,0.93,0.95,0.25)
steel=L.solid_mat('Stairwell - Brushed Steel Rail',(0.8,0.8,0.82,1),roughness=0.25,metallic=1.0)
nm='Central Stairwell Openings - Glass Balustrade'
o=bpy.data.objects.get(nm)
if o: bpy.data.objects.remove(o,do_unlink=True)
m=L.Mesh(nm)
for a0,a1 in SECT:
    m.sector(a0,a1-2.0,R1+0.02,R1+0.035,MF,MF+1.00,glass)          # glass along the outer edge
    m.sector(a0,a1-2.0,R1+0.005,R1+0.05,MF+1.00,MF+1.05,steel)     # cap rail
    m.sector(a0-0.1,a0+0.02,R0,R1+0.035,MF,MF+1.00,glass)           # closed low end
    m.sector(a0-0.1,a0+0.02,R0,R1+0.05,MF+1.00,MF+1.05,steel)
m.build(bpy.data.collections['02 - Interior Architecture'],uv_scale=1.0,smooth_angle=30)
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend'); print('BALUSTRADE OK')
