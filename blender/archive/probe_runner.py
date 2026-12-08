import bpy, json
from mathutils import Vector
o=bpy.data.objects['Lower Bar - Persian Runner 2']; me=o.data
top=[p for p in me.polygons if p.material_index==0 and p.normal.z>0.9]
down=[p for p in me.polygons if p.material_index==0 and p.normal.z<-0.9]
print('RP faces',len(me.polygons),'top',len(top),'down',len(down),'area top',round(sum(p.area for p in top),2), 'down',round(sum(p.area for p in down),2))
cs=[p.center for p in me.polygons if p.material_index==0 and abs(p.normal.z)>0.9][:4000:40]
print('RP centers',[(round(c.x,2),round(c.y,2)) for c in cs])
