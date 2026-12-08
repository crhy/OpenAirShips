import bpy
n=[]
for lc in bpy.context.view_layer.layer_collection.children:
    if lc.exclude and lc.name.startswith(('07 - Edible Wedding','09 - Meadow','90 - Environment')): lc.exclude=False; n.append(lc.name)
bpy.ops.wm.save_as_mainfile(filepath='/media/rhy/data/OpenAirShipsBlender/AirShip - Structural Complete.blend')
print('UNHIDE',n)
