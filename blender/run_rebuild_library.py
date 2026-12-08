import bpy, os, json
ROOT='/media/rhy/data/OpenAirShipsBlender/'
exec(compile(open(ROOT+'lower_01_library.py').read(),'lower_01_library.py','exec'),{'__name__':'__hl__'})
dst=ROOT+'AirShip - Lower Deck Library.blend'
bpy.ops.wm.save_as_mainfile(filepath=dst)
with open(ROOT+'recovery_review/rebuild_done.json','w') as f:
    json.dump({'saved':dst,'bytes':os.path.getsize(dst)},f)
print('REBUILD OK')
