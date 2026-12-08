"""Work out which way every seat actually faces, from the backrest geometry."""
import bpy, math, json
from mathutils import Vector
ROOT='/media/rhy/data/OpenAirShipsBlender/'
CX,CY=0.923723,0.925320
SEATS=('sofa','Sofa','chair','Chair','ottoman','Ottoman','bench')
OUT=[]
for o in bpy.data.objects:
    if o.type!='MESH' or not o.data.vertices or not o.users_collection: continue
    nm=o.name
    if not any(s in nm for s in SEATS): continue
    pts=[o.matrix_world@v.co for v in o.data.vertices]
    zmin=min(p.z for p in pts); zmax=max(p.z for p in pts)
    if zmax-zmin < 0.35: continue
    cut=zmin+(zmax-zmin)*0.62
    hi=[p for p in pts if p.z>=cut]
    if len(hi)<8: continue
    call=Vector((sum(p.x for p in pts)/len(pts), sum(p.y for p in pts)/len(pts),0))
    chi=Vector((sum(p.x for p in hi)/len(hi), sum(p.y for p in hi)/len(hi),0))
    back=(chi-call)
    if back.length<1e-4: continue
    back.normalize()
    radial=Vector((call.x-CX, call.y-CY,0))
    r=radial.length
    if r<1e-4: continue
    radial.normalize()
    # backrest should point INWARD (toward the core) for a seat facing the glass
    dot=back.dot(radial)
    OUT.append({'obj':nm,'r':round(r,2),'z':round(zmin,2),
                'back_dot_radial':round(dot,3),
                'faces':'GLASS' if dot<-0.25 else ('CORE' if dot>0.25 else 'sideways')})
OUT.sort(key=lambda d:d['obj'])
summary={'GLASS':0,'CORE':0,'sideways':0}
for x in OUT: summary[x['faces']]+=1
with open(ROOT+'recovery_review/seating_facing.json','w') as f:
    json.dump({'summary':summary,'seats':OUT},f,indent=1)
print('SEATING OK', summary)
