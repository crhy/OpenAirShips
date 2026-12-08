"""Persistent headless Blender: exec jobq/*.py in order, write jobq/<name>.out, rename to .done."""
import bpy, os, time, glob, traceback, io, contextlib
Q='/media/rhy/data/OpenAirShipsBlender/jobq/'
print('JOBSERVER READY',flush=True)
open(Q+'READY','w').write('1')
while True:
    js=sorted(glob.glob(Q+'*.py'))
    if not js: time.sleep(1); continue
    j=js[0]; buf=io.StringIO()
    try:
        with contextlib.redirect_stdout(buf):
            exec(compile(open(j).read(),j,'exec'),{'__name__':'__main__','bpy':bpy})
    except SystemExit: 
        open(j[:-3]+'.out','w').write(buf.getvalue()+'\nEXIT'); os.rename(j,j+'.done'); break
    except Exception: buf.write('\nJOBERROR\n'+traceback.format_exc())
    open(j[:-3]+'.out','w').write(buf.getvalue()+'\nJOBEND\n'); os.rename(j,j+'.done')
