import bpy, bmesh, math, sys, collections
from mathutils import Vector
ROOT='/media/rhy/data/OpenAirShipsBlender/'; sys.path.insert(0,ROOT); import interior_lib as L, glb_lib as G
CX,CY=0.923723,0.925320; MF=-12.209; LD=-15.3734
def ang(v): return math.degrees(math.atan2(v.y-CY,v.x-CX))%360
def rr(v): return math.hypot(v.x-CX,v.y-CY)
dg=bpy.context.evaluated_depsgraph_get(); scn=bpy.context.scene
# stool materials
st=[o for o in bpy.data.objects if o.name.startswith('Bar - Bar Stool 1 |')]
for o in st: print('P3 STOOL',o.name,[(s.link,s.material.name if s.material else None) for s in o.material_slots])
# kitchen run parts
run=bpy.data.objects['Upper Kitchen - Counter Run']; mw=run.matrix_world
mats=[s.material.name for s in run.material_slots]
bm=bmesh.new(); bm.from_mesh(run.data); seen=set()
for f0 in bm.faces:
    if f0.index in seen: continue
    q=[f0]; seen.add(f0.index); fs=[]
    while q:
        f=q.pop(); fs.append(f)
        for e in f.edges:
            for g in e.link_faces:
                if g.index not in seen: seen.add(g.index); q.append(g)
    vs=[mw@v.co for f in fs for v in f.verts]
    rs=[rr(v) for v in vs]; an=[ang(v) for v in vs]
    print('P3 RUN %-26s r %.2f..%.2f  a %.1f..%.1f z %.2f..%.2f'%(mats[fs[0].material_index][:26],min(rs),max(rs),min(an),max(an),min(v.z for v in vs),max(v.z for v in vs)))
print('P3 GLASS r at floor %.2f at +0.45 %.2f at worktop %.2f'%(L.glass_radius(MF),L.glass_radius(MF+0.45),L.glass_radius(MF+0.96)))
isl=bpy.data.objects['Upper Kitchen - Bar']; V=[isl.matrix_world@v.co for v in isl.data.vertices]
print('P3 ISLAND r %.2f..%.2f a %.1f..%.1f z %.2f..%.2f faces %d'%(min(map(rr,V)),max(map(rr,V)),min(map(ang,V)),max(map(ang,V)),min(v.z for v in V),max(v.z for v in V),len(isl.data.polygons)))
# ceiling heights at dining chandelier and media TV
for n in ('Dining - Chandelier','Media Lounge','Media - Console'):
    o=bpy.data.objects.get(n)
    if not o: continue
    P=[m.matrix_world@v.co for m in G.hier(o) if m.type=='MESH' for v in m.data.vertices]; c=sum(P,Vector())/len(P)
    h,l,nn,i,ob,_=scn.ray_cast(dg,Vector((c.x,c.y,max(p.z for p in P)+0.01)),Vector((0,0,1)),distance=5)
    print('P3 %s top %.3f ceiling above %s %s'%(n,max(p.z for p in P),round(l.z,3) if h else None,ob.name if h else None))
# duct materials seen from the main deck
cnt=collections.Counter()
for pier in range(0,360,45):
    for side in (-1,1):
        for r in (20,23,26):
            for z in (MF+0.5,MF+1.5,MF+2.5):
                o=Vector((CX+r*math.cos(math.radians(pier+side*15)),CY+r*math.sin(math.radians(pier+side*15)),z))
                t=Vector((CX+r*math.cos(math.radians(pier)),CY+r*math.sin(math.radians(pier)),z))
                h,l,nn,i,ob,_=scn.ray_cast(dg,o,(t-o).normalized(),distance=8)
                if h:
                    me=ob.evaluated_get(dg).data; p=me.polygons[i]
                    cnt[(ob.name[:30],ob.material_slots[p.material_index].material.name[:36])]+=1
print('P3 DUCTMATS',cnt.most_common(8))
# hull deck plate under the main floor near the stair runs
ex=bpy.data.objects['Airship - Complete Exterior']; em=ex.data; ew=ex.matrix_world; R3=ew.to_3x3()
sz=[]
for p in em.polygons:
    c=ew@p.center
    if -12.36<c.z<-12.2 and rr(c)<12.5 and abs((R3@p.normal).normalized().z)>0.95: sz.append(p.area)
print('P3 HULLPLATE faces near core',len(sz),'max area',round(max(sz),3) if sz else None)
for n in ('Central Staircase - Curved Segment B','Central Staircase 02 - Curved Segment B','Central Staircase - Curved Segment A'):
    o=bpy.data.objects.get(n); V=[o.matrix_world@v.co for v in o.data.vertices]
    print('P3 STAIR',n,'z %.2f..%.2f r %.2f..%.2f a %.1f..%.1f'%(min(v.z for v in V),max(v.z for v in V),min(map(rr,V)),max(map(rr,V)),min(map(ang,V)),max(map(ang,V))))
