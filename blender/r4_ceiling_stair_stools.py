"""Round 4: ceilings gloss white; stair banister above the main floor removed inside the
stairwell openings (glass balustrade takes over); bar stools pushed out of the thrust pipes."""
import bpy, bmesh, math, sys, json
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
ROOT='/media/rhy/data/OpenAirShipsBlender/'; sys.path.insert(0,ROOT); import interior_lib as L, glb_lib as G
CX,CY=0.923723,0.925320; MF=-12.209; LD=-15.3734
def rr(v): return math.hypot(v.x-CX,v.y-CY)
def ang(v): return math.degrees(math.atan2(v.y-CY,v.x-CX))%360
R={}
gw=bpy.data.materials.get('Ceiling - Gloss White') or bpy.data.materials.new('Ceiling - Gloss White')
gw.use_nodes=True; b=gw.node_tree.nodes.get('Principled BSDF')
b.inputs['Base Color'].default_value=(0.95,0.95,0.945,1); b.inputs['Roughness'].default_value=0.08
if 'Coat Weight' in b.inputs: b.inputs['Coat Weight'].default_value=0.5
gw.diffuse_color=(0.95,0.95,0.945,1)
# lower-deck ceilings: downward faces in the between-decks band
for n in ('Airship - Complete Exterior','Main Floor - Marble Deck'):
    o=bpy.data.objects[n]; me=o.data; mw=o.matrix_world; R3=mw.to_3x3()
    if gw.name not in [m.name for m in me.materials if m]: me.materials.append(gw)
    gi=[i for i,m in enumerate(me.materials) if m and m.name==gw.name][0]; k=0
    for p in me.polygons:
        c=mw@p.center
        if -12.42<c.z<-12.19 and rr(c)<27.5 and (R3@p.normal).normalized().z<-0.9:
            p.material_index=gi; k+=1
    me.update(); R[n+' ceiling faces']=k
# main-deck ceiling plaster -> gloss white
cp=bpy.data.materials.get('OP - Ceiling Plaster (chalk)')
if cp and cp.use_nodes:
    bb=next((x for x in cp.node_tree.nodes if x.type=='BSDF_PRINCIPLED'),None)
    if bb:
        for l in list(bb.inputs['Base Color'].links): cp.node_tree.links.remove(l)
        bb.inputs['Base Color'].default_value=(0.95,0.95,0.945,1); 
        for l in list(bb.inputs['Roughness'].links): cp.node_tree.links.remove(l)
        bb.inputs['Roughness'].default_value=0.08
        if 'Coat Weight' in bb.inputs: bb.inputs['Coat Weight'].default_value=0.5
    cp.diffuse_color=(0.95,0.95,0.945,1)
# stair banister above the main floor inside the openings
SECT=[(61.0,122.2),(241.0,302.2)]
for n in ('Central Staircase - Curved Segment B','Central Staircase 02 - Curved Segment B'):
    o=bpy.data.objects[n]; mw=o.matrix_world; inv=mw.inverted()
    mats=[s.material.name if s.material else '' for s in o.material_slots]
    rail_idx={i for i,m in enumerate(mats) if not any(k in m.lower() for k in ('tread','oak','wood','walnut','timber','step'))}
    bm=bmesh.new(); bm.from_mesh(o.data)
    fs=[f for f in bm.faces if f.material_index in rail_idx]
    geom=list({e for f in fs for e in f.edges})+fs+list({v for f in fs for v in f.verts})
    bmesh.ops.bisect_plane(bm,geom=geom,plane_co=inv@Vector((0,0,MF+0.01)),plane_no=(inv.to_3x3()@Vector((0,0,1))).normalized(),dist=1e-5)
    dead=[]
    for f in bm.faces:
        if f.material_index not in rail_idx: continue
        c=mw@f.calc_center_median()
        if c.z>MF+0.01 and any(0<=(ang(c)-a0)%360<=(a1-a0) for a0,a1 in SECT): dead.append(f)
    bmesh.ops.delete(bm,geom=dead,context='FACES'); bm.to_mesh(o.data); bm.free(); o.data.update()
    R[n+' rail faces removed']=len(dead); R[n+' rail materials']=[mats[i] for i in rail_idx]
# stools out of the thrust pipes
bpy.context.view_layer.update()
ex=bpy.data.objects['Airship - Complete Exterior']; ew=ex.matrix_world
def hull_bvh(lo,hi):
    Vs=[];Fs=[];idx={}
    for p in ex.data.polygons:
        c=ew@p.center
        if all(lo[i]<c[i]<hi[i] for i in range(3)):
            f=[]
            for vi in p.vertices:
                if vi not in idx: idx[vi]=len(Vs); Vs.append(ew@ex.data.vertices[vi].co)
                f.append(idx[vi])
            Fs.append(f)
    return BVHTree.FromPolygons(Vs,Fs) if Fs else None
def obj_bvh(o):
    mv=[];mf=[]
    for m in G.hier(o):
        if m.type!='MESH': continue
        b_=len(mv); mv+=[m.matrix_world@v.co for v in m.data.vertices]; mf+=[[b_+i for i in p.vertices] for p in m.data.polygons]
    return BVHTree.FromPolygons(mv,mf), mv
moved={}; removed=[]
for st in [o for o in bpy.data.objects if o.parent is None and ' - Bar Stool ' in o.name]:
    _,V=obj_bvh(st)
    lo=Vector([min(p[i] for p in V)-0.6 for i in range(3)]); hi=Vector([max(p[i] for p in V)+0.6 for i in range(3)])
    H=hull_bvh(lo,hi)
    if H is None: continue
    ok=False
    for step in range(25):
        B,V=obj_bvh(st)
        if not H.overlap(B): ok=True; break
        c=sum(V,Vector())/len(V); loc,nrm,idx,dist=H.find_nearest(c)
        d=Vector((c.x-loc.x,c.y-loc.y,0))
        d=d.normalized() if d.length>1e-4 else Vector((c.x-CX,c.y-CY,0)).normalized()
        st.location+=d*0.02; bpy.context.view_layer.update()
    if ok and step>0: moved[st.name]=round(step*0.02,2)
    if not ok: removed.append(st.name); G.remove_tree(st.name)
R['stools_moved']=moved; R['stools_removed']=removed
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('R4B',json.dumps(R))
