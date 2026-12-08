"""Read-only geometry audit and close view of the meadow water feature."""
import bpy, json
from mathutils import Vector

ROOT='/media/rhy/data/OpenAirShipsBlender'
C=Vector((.923723,.925320,18.0170498))
col=bpy.data.collections.get('09 - Meadow Garden and Water Feature')
assert col
names={o.name for o in col.objects}
required={
 'Meandering meadow knolls - tile path reveal',
 'Natural root flares - orchard and palms',
 'Grape vines - Grounded lower stems',
 'Water feature - Clear lily pond',
 'Water feature - River stone pond rim and cascade',
 'Water feature - Lily pads and blossoms'
}
missing=sorted(required-names)
visible_planters=[o.name for o in bpy.context.scene.objects if o.name.startswith('Grape planter') and not o.hide_render]
pot_faces={}
for o in bpy.context.scene.objects:
 if o.type=='MESH' and (o.name.startswith('Orchard ') or o.name.startswith('Date palm ') or o.name.startswith('Edible wedding border')):
  pot_faces[o.name]=sum(1 for p in o.data.polygons if p.material_index in {0,1,15})
report={
 'missing_required':missing,
 'visible_grape_planters':visible_planters,
 'remaining_planter_faces':sum(pot_faces.values()),
 'meadow_object_count':len(col.objects),
 'path_mesh_faces':len(bpy.data.objects['Meandering meadow knolls - tile path reveal'].data.polygons),
 'water_surface_faces':len(bpy.data.objects['Water feature - Clear lily pond'].data.polygons),
 'passed':not missing and not visible_planters and sum(pot_faces.values())==0
}
with open(ROOT+'/recovery_review/meadow_garden_validation.json','w') as f:json.dump(report,f,indent=2)
pond=Vector((11.423723,5.325320,18.10))
for screen in bpy.data.screens:
 for area in screen.areas:
  if area.type=='VIEW_3D':
   rv=area.spaces.active.region_3d
   rv.view_location=pond+Vector((0,0,.35))
   rv.view_rotation=Vector((-.72,-1.0,.82)).to_track_quat('Z','Y')
   rv.view_distance=8.5
   rv.view_perspective='PERSP'
   area.spaces.active.shading.type='MATERIAL'
   area.tag_redraw()
print('MEADOW_VALIDATION',json.dumps(report))
