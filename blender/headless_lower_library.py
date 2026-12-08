import bpy, os, json, sys
ROOT='/media/rhy/data/OpenAirShipsBlender/'
log=[]
for f in ('fix_bore_ring_live.py','lower_01_library.py'):
    exec(compile(open(ROOT+f).read(), f, 'exec'), {'__name__':'__headless__'})
    log.append(f)
    print('RAN', f); sys.stdout.flush()
dst=ROOT+'AirShip - Lower Deck Library.blend'
bpy.ops.wm.save_as_mainfile(filepath=dst)
print('SAVED', dst, os.path.getsize(dst)); sys.stdout.flush()
with open(ROOT+'recovery_review/headless_done.json','w') as fh:
    json.dump({'ran':log,'saved':dst,'bytes':os.path.getsize(dst)}, fh, indent=1)
