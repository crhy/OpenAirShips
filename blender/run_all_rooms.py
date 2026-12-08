import bpy, os, json
ROOT='/media/rhy/data/OpenAirShipsBlender/'
exec(compile(open(ROOT+'lower_all_rooms.py').read(),'lower_all_rooms.py','exec'),{'__name__':'__hl__'})
dst=ROOT+'AirShip - Lower Deck Blockout.blend'
bpy.ops.wm.save_as_mainfile(filepath=dst)
with open(ROOT+'recovery_review/all_rooms_done.json','w') as f:
    json.dump({'saved':dst,'bytes':os.path.getsize(dst)},f)
print('SAVED', dst)
