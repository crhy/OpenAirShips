import bpy, sys, json
ROOT='/media/rhy/data/OpenAirShipsBlender/'
sys.path.insert(0, ROOT)
for f in ('lower_01_library.py','lower_all_rooms.py'):
    exec(compile(open(ROOT+f).read(), f, 'exec'), {'__name__':'__rb__'})
    print('RAN',f); sys.stdout.flush()
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('REBUILD OK')
