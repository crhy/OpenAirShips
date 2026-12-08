"""One-shot finishing pass: soften the planted edge and save the final scene."""
import bpy, json
from mathutils import Vector

ROOT='/media/rhy/data/OpenAirShipsBlender'
ob=bpy.data.objects['Meandering meadow knolls - tile path reveal']
assert not ob.modifiers.get('Naturally rounded meadow edge')

# Subdivision ahead of the shallow soil depth rounds the polar-grid silhouette.
for mod in list(ob.modifiers):
    ob.modifiers.remove(mod)
sub=ob.modifiers.new('Naturally rounded meadow edge','SUBSURF')
sub.subdivision_type='CATMULL_CLARK'
sub.levels=2
sub.render_levels=2
sub.show_only_control_edges=True
solid=ob.modifiers.new('Soft planted edge depth','SOLIDIFY')
solid.thickness=.045
solid.offset=-1.0
bev=ob.modifiers.new('Soft knoll edge','BEVEL')
bev.width=.018
bev.segments=2

bpy.context.scene['meadow_edge_finish']='subdivision_level_2'
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'/AirShip - Meadow Wedding Garden.blend')

report={'object':ob.name,'base_faces':len(ob.data.polygons),'subdivision_levels':2,
        'modifier_order':[m.type for m in ob.modifiers],'saved':bpy.data.filepath}
with open(ROOT+'/recovery_review/meadow_edge_finish.json','w') as f:json.dump(report,f,indent=2)

# Return to an overall composition so the whole circulation plan is visible.
C=Vector((.923723,.925320,18.0170498))
for screen in bpy.data.screens:
 for area in screen.areas:
  if area.type=='VIEW_3D':
   rv=area.spaces.active.region_3d
   rv.view_location=C+Vector((0,0,.7))
   rv.view_rotation=Vector((-.72,-1.0,1.32)).to_track_quat('Z','Y')
   rv.view_distance=33.0
   rv.view_perspective='PERSP'
   area.spaces.active.shading.type='MATERIAL'
   area.tag_redraw()
print('MEADOW_EDGE_FINISH',json.dumps(report))
