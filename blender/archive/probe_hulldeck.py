import bpy, math, collections
CX,CY=0.923723,0.925320
ex=bpy.data.objects['Airship - Complete Exterior']; em=ex.data; ew=ex.matrix_world; R3=ew.to_3x3()
cnt=collections.Counter(); area=collections.Counter()
for p in em.polygons:
    c=ew@p.center; n=(R3@p.normal).normalized()
    r=math.hypot(c.x-CX,c.y-CY)
    if n.z>0.98 and -15.40<c.z<-15.36 and 7.5<r<26.5:
        k=(round(c.z,3), ex.material_slots[p.material_index].material.name); cnt[k]+=1; area[k]+=p.area
for k in cnt: print('HD',k,cnt[k],round(area[k],1))
print('HD verts total',len(em.vertices),'faces',len(em.polygons))
