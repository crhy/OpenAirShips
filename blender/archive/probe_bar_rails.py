import bpy, json
from mathutils import Vector
out={}
for o in bpy.data.objects:
    if o.parent is None and ('Foot Rail' in o.name or 'Stool' in o.name) and ('Bar' in o.name):
        pts=[]; st=[o]
        while st:
            c=st.pop(); st.extend(c.children)
            if c.type=='MESH': pts+= [c.matrix_world@v.co for v in c.data.vertices]
        out[o.name]={'pts':[[round(p.x,3),round(p.y,3),round(p.z,3)] for p in pts[::max(1,len(pts)//4000)]],
                     'cols':[c.name for c in o.users_collection]}
json.dump(out,open('/media/rhy/data/OpenAirShipsBlender/recovery_review/bar_rails.json','w'))
print('RAILS',[(k,len(v['pts']),v['cols']) for k,v in out.items()])
