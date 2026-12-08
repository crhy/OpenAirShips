import bpy,json
ROOT='/media/rhy/data/OpenAirShipsBlender'
collection_names=['Procedural Stair Studies','Reference - Modern Spiral Stair Asset','Empty Placeholders','Archived Character References (Hidden)']
collections=[bpy.data.collections[n] for n in collection_names]
targets=set(o for c in collections for o in c.objects)
assert len(targets)==12, [o.name for o in targets]
preserve=set(bpy.context.scene.objects)-targets
users=bpy.data.user_map(subset=targets)
for o in targets:
    external=[u.name for u in users.get(o,set()) if isinstance(u,bpy.types.Object) and u not in targets]
    assert not external,(o.name,external)
snapshot={o.name:(o.type,len(o.data.vertices) if o.type=='MESH' else None) for o in preserve}
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'/AirShip - Before Test Cleanup.blend',copy=True)
removed=sorted(o.name for o in targets)
for o in targets:bpy.data.objects.remove(o,do_unlink=True)
for c in collections:
    assert not c.objects and not c.children
    bpy.data.collections.remove(c)
for name in ['Reference & Construction','Export - Empty']:
    c=bpy.data.collections.get(name)
    if c and not c.objects and not c.children:bpy.data.collections.remove(c)
after={o.name:(o.type,len(o.data.vertices) if o.type=='MESH' else None) for o in bpy.context.scene.objects}
assert snapshot==after,'Unexpected change to retained scene objects'
assert 'Scale Reference - Aya (Seated, Sun Deck)' in after
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'/AirShip - Sun Deck Tile - Clean.blend')
with open(ROOT+'/recovery_review/test_cleanup_report.json','w') as f:
    json.dump({'removed':removed,'preserved_scene_objects':len(after),'backup':'AirShip - Before Test Cleanup.blend','saved':bpy.data.filepath},f,indent=2)
