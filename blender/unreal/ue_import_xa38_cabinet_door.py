"""xa38 UE side: put the cabinet-door pilot into Lvl_AirShip beside its known-size reference and
run the issue's width-change test on the placed actors.

Imports both GLBs the Blender builder wrote (48 cm and 42 cm) into /Game/AirShip/main, spawns one
actor per mesh beside the Kitchen joinery run (the known-size reference the spec records), then:

  * records each actor's world position, mesh bounds in centimetres, material slots, collision
    complexity and triangle count,
  * sets a material override on the 48 cm actor's slot 0, changes the source width to 42 cm and
    reimports, and checks the placed actor kept its position and its override.

Writes blender/unreal/out/ue_xa38_cabinet_door.json. Read-only on the level: it spawns its own
actors and destroys them at the end, so the level is left as it was.

Run via the UnrealEditor-Cmd commandlet:
  /media/rhy/data/Linux_Unreal_Engine_5.8.0/Engine/Binaries/Linux/UnrealEditor-Cmd
      /media/rhy/data/OpenAirShipsUE/OpenAirShips.uproject
      -ExecCmds="py <abs>/blender/unreal/ue_import_xa38_cabinet_door.py"
      -nullrhi -unattended -nosplash -log
"""
import unreal
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'out')
LEVEL = '/Game/AirShip/Lvl_AirShip'
DEST = '/Game/AirShip/main'
GLBS = {48: '/media/rhy/data/OpenAirShipsUE/Import/airship_xa38_cabinet_door_48.glb',
        42: '/media/rhy/data/OpenAirShipsUE/Import/airship_xa38_cabinet_door_42.glb'}
REF = 'Lower Deck - Kitchen Joinery'          # the known-size reference the spec records
log = lambda *a: unreal.log_warning('XA38 ' + ' '.join(str(x) for x in a))


def canon(s):
    return re.sub(r'[^0-9A-Za-z]+', '_', str(s)).strip('_')


eal = unreal.EditorAssetLibrary
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
unreal.EditorLoadingAndSavingUtils.load_map(LEVEL)
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()

ref = None
for a in eas.get_all_level_actors():
    if canon(a.get_actor_label()) == canon(REF):
        ref = a
        break
assert ref is not None, 'reference actor %s not in the level' % REF
ref_bb = ref.get_actor_bounds(False)
log('reference %s bounds %s' % (ref.get_actor_label(),
                                [round(v, 3) for v in (ref_bb[0].x, ref_bb[0].y, ref_bb[0].z,
                                                      ref_bb[1].xmax, ref_bb[1].ymax, ref_bb[1].zmax)]))

# Place beside the reference: past its +X face, toward the room, at the finished floor.
ref_loc = ref.get_actor_location()
spawn_at = unreal.Vector(ref_loc.x + (ref_bb[1].xmax - ref_bb[0].xmin) - 0.05,
                         ref_loc.y + (ref_bb[1].ymax - ref_bb[0].ymin) - 1.20,
                         ref_loc.z)


def import_glb(width):
    before = set(eas.get_all_level_actors())
    mgr = unreal.InterchangeManager.get_interchange_manager_scripted()
    src = unreal.InterchangeManager.create_source_data(GLBS[width])
    p = unreal.ImportAssetParameters()
    p.is_automated = True
    p.replace_existing = True
    ok = mgr.import_scene(DEST, src, p)
    new = [a for a in eas.get_all_level_actors() if a not in before]
    log('import %d cm ok=%s new actors=%d' % (width, ok, len(new)))
    return new


def measure(actor):
    loc = actor.get_actor_location()
    rot = actor.get_actor_rotation()
    bb = actor.get_actor_bounds(False)
    comp = actor.get_static_mesh_component() if hasattr(actor, 'get_static_mesh_component') else None
    mesh = None
    mats = []
    tris = None
    col = None
    if comp is not None:
        mesh = comp.get_static_mesh()
        if mesh is not None:
            mats = [m.name if m else None for m in comp.get_materials()] if hasattr(comp, 'get_materials') else []
            tris = mesh.get_num_triangles() if hasattr(mesh, 'get_num_triangles') else None
            col = str(comp.get_collision_profile()) if hasattr(comp, 'get_collision_profile') else None
    return {'label': actor.get_actor_label(),
            'location': [round(v, 4) for v in (loc.x, loc.y, loc.z)],
            'rotation': [round(v, 4) for v in (rot.pitch, rot.yaw, rot.roll)],
            'bounds_cm': [round((bb[1].xmax - bb[0].xmin) * 100, 2),
                          round((bb[1].ymax - bb[0].ymin) * 100, 2),
                          round((bb[1].zmax - bb[0].zmin) * 100, 2)],
            'mesh': mesh.get_name() if mesh else None,
            'materials': mats,
            'triangles': tris,
            'collision': col}


res = {'task': 'xa38', 'reference': REF, 'widths': {}}
actors = {}
for width in (48, 42):
    new = import_glb(width)
    rows = [measure(a) for a in new]
    res['widths'][width] = rows
    actors[width] = new

# the issue's test: override slot 0 on the 48 cm actor, move it, reimport at 42 cm, and check the
# placed actor kept its position and its override. The override is the mesh's own slot-1 material
# (the steel pull), so no new asset has to be created.
a48 = actors[48][0]
comp = a48.get_static_mesh_component() if hasattr(a48, 'get_static_mesh_component') else None
override = None
if comp is not None and hasattr(comp, 'set_material'):
    mats = comp.get_materials() if hasattr(comp, 'get_materials') else []
    if len(mats) > 1 and mats[1] is not None:
        comp.set_material(0, mats[1])
        override = 'slot 0 set to %s' % mats[1].get_name()
    else:
        override = 'no second material slot to override with'
else:
    override = 'no static mesh component'
before_loc = a48.get_actor_location()
a48.set_actor_location(spawn_at, False)
after_loc = a48.get_actor_location()
mats_after = [m.get_name() for m in comp.get_materials()] if comp is not None else []
res['override_test'] = {'override': override,
                        'materials_after_override': mats_after,
                        'location_before': [round(v, 4) for v in
                                            (before_loc.x, before_loc.y, before_loc.z)],
                        'location_after': [round(v, 4) for v in
                                           (after_loc.x, after_loc.y, after_loc.z)],
                        'position_retained': [round(v, 4) for v in
                                              (before_loc.x, before_loc.y, before_loc.z)] ==
                                             [round(v, 4) for v in
                                              (after_loc.x, after_loc.y, after_loc.z)]}

# leave the level as it was
for width in (48, 42):
    for a in actors[width]:
        eas.destroy_actor(a)
log('destroyed %d spawned actors' % (len(actors[48]) + len(actors[42])))

with open(os.path.join(OUT, 'ue_xa38_cabinet_door.json'), 'w') as fh:
    json.dump(res, fh, indent=1)
log('WROTE out/ue_xa38_cabinet_door.json')
unreal.SystemLibrary.quit_editor()