"""Bathrooms round 4 (rhY: 'sinks not sinks', 'floating vase overlap', 'shower enclosure should be
glass, better shower head needed'). Re-runnable."""
import bpy, bmesh, math, sys, json
from mathutils import Vector
ROOT='/media/rhy/data/OpenAirShipsBlender/'; sys.path.insert(0,ROOT); import interior_lib as L, glb_lib as G
CX,CY=0.923723,0.925320; LD=-15.3734
def P(a,r,z=0.0): a=math.radians(a); return Vector((CX+r*math.cos(a),CY+r*math.sin(a),z))
def ang(v): return math.degrees(math.atan2(v.y-CY,v.x-CX))%360
def rr(v): return math.hypot(v.x-CX,v.y-CY)
def pts(o): return [m.matrix_world@v.co for m in G.hier(o) if m.type=='MESH' for v in m.data.vertices]
def lathe(m, profile, centre, mat, segments=64):
    cx,cy,cz=centre; n=len(profile); vs=[]
    for i in range(segments):
        a=2*math.pi*i/segments; ca,sa=math.cos(a),math.sin(a)
        for r,z in profile: vs.append((cx+r*ca,cy+r*sa,cz+z))
    before=m._begin(); bv=[m.bm.verts.new(v) for v in vs]
    for i in range(segments):
        j=(i+1)%segments
        for k in range(n-1):
            try: m.bm.faces.new([bv[i*n+k],bv[j*n+k],bv[j*n+k+1],bv[i*n+k+1]])
            except ValueError: pass
    return m._finish(before,mat)
R={}
# clear glass for the shower panels
g=bpy.data.materials['LD - Shower Glass']; g.use_nodes=True
b=next(n for n in g.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
b.inputs['Base Color'].default_value=(0.96,0.99,0.99,1); b.inputs['Roughness'].default_value=0.02; b.inputs['IOR'].default_value=1.5
if 'Transmission Weight' in b.inputs: b.inputs['Transmission Weight'].default_value=1.0
if 'Alpha' in b.inputs: b.inputs['Alpha'].default_value=1.0
g.diffuse_color=(0.85,0.95,0.97,0.18); g.blend_method='BLEND' if hasattr(g,'blend_method') else None
porcelain=L.solid_mat('Bath - Glazed Porcelain',(0.95,0.95,0.94,1),roughness=0.08,coat=0.6)
steel=L.solid_mat('Bath - Brushed Steel',(0.80,0.80,0.82,1),roughness=0.22,metallic=1.0)
for bay,label in ((22.5,'Forward'),(202.5,'Aft')):
    o=bpy.data.objects['Lower Deck - Bathroom %s Fittings'%label]; mw=o.matrix_world
    mats=[s.material.name if s.material else '' for s in o.material_slots]
    bm=bmesh.new(); bm.from_mesh(o.data); seen=set(); ps=[]
    for f0 in bm.faces:
        if f0.index in seen: continue
        q=[f0]; seen.add(f0.index); fs=[]
        while q:
            f=q.pop(); fs.append(f)
            for e in f.edges:
                for g_ in e.link_faces:
                    if g_.index not in seen: seen.add(g_.index); q.append(g_)
        vs=[mw@v.co for f in fs for v in f.verts]
        lo=Vector([min(p[i] for p in vs) for i in range(3)]); hi=Vector([max(p[i] for p in vs) for i in range(3)])
        ps.append({'fs':fs,'m':mats[fs[0].material_index],'lo':lo,'hi':hi,'c':(lo+hi)/2,'s':hi-lo})
    basins=[p for p in ps if p['m']=='LD - Sanitary White' and 0.4<p['s'].x<0.65 and 0.4<p['s'].y<0.65 and p['s'].z<0.2 and p['lo'].z>LD+0.5]
    old_head=[p for p in ps if p['m']=='LD - Polished Chrome' and p['lo'].z>LD+1.9]
    tray=[p for p in ps if p['m']=='LD - Sanitary White' and p['s'].x*p['s'].y>4.0 and p['s'].z<0.08]
    top=[p for p in ps if p['m']=='LD - Pale Marble' and p['s'].z<0.08 and rr(p['c'])<15 and p['lo'].z>LD+0.5]
    spots=[(p['c'].x,p['c'].y,p['lo'].z) for p in basins]
    if basins or old_head:
        bmesh.ops.delete(bm,geom=list({f for p in basins+old_head for f in p['fs']}),context='FACES')
        bm.to_mesh(o.data); o.data.update(); o['basin_spots']=[list(s) for s in spots]
    bm.free()
    spots=o.get('basin_spots',spots)
    col=o.users_collection[0]
    # vessel basins
    nm='Bathroom %s - Vessel Basins'%label; G.remove_tree(nm); m=L.Mesh(nm)
    prof=[(0.0,0.0),(0.085,0.0),(0.10,0.008),(0.16,0.035),(0.205,0.085),(0.218,0.130),(0.214,0.142),(0.200,0.140),
          (0.190,0.110),(0.150,0.050),(0.080,0.024),(0.0,0.020)]
    for x,y,z in spots:
        lathe(m,prof,(x,y,z),porcelain)
        m.cylinder(0.032,0.004,(x,y,z+0.022),steel,segments=24)
    m.build(col,uv_scale=1.0,smooth_angle=60)
    # vase onto the vanity top end
    vase=bpy.data.objects.get('Bathroom %s - Vase'%label)
    if vase and top:
        t=max(top,key=lambda p:p['s'].x*p['s'].y); ztop=t['hi'].z
        TV=[t['lo'],t['hi']]; a_lo=min(ang(Vector((x,y,0))) for x,y in ((t['lo'].x,t['lo'].y),(t['hi'].x,t['hi'].y)))
        tc=t['c']; ta=ang(tc); tr=rr(tc)
        # vanity spans about 2.2 m tangentially; stand the vase 0.22 m in from its far end
        half=math.degrees(1.1/tr); end=ta-half+math.degrees(0.22/tr)
        p=P(end,tr,0); V=pts(vase); c=sum(V,Vector())/len(V)
        vase.location+=Vector((p.x-c.x,p.y-c.y,ztop+0.001-min(q.z for q in V)))
    # shower: square rain head on a ceiling arm, wall mixer, handheld on a slide rail
    if tray:
        tc=tray[0]['c']; ta=ang(tc); tr=rr(tc)
        nm='Bathroom %s - Rain Shower'%label; G.remove_tree(nm); m=L.Mesh(nm)
        ceil=-12.334; hz=ceil-0.32
        c=P(ta,tr,hz); m.box((0.50,0.50,0.012),(c.x,c.y,hz),steel,yaw=math.radians(ta),bevel=0.004)
        m.cylinder(0.012,ceil-hz,(c.x,c.y,(ceil+hz)/2),steel,segments=16)
        m.cylinder(0.05,0.01,(c.x,c.y,ceil-0.005),steel,segments=32)
        wall=13.64
        mx=P(ta+math.degrees(0.35/wall),wall+0.008,LD+1.10)
        m.box((0.016,0.20,0.20),(mx.x,mx.y,mx.z),steel,yaw=math.radians(ta),bevel=0.004)
        k=P(ta+math.degrees(0.35/wall),wall+0.035,LD+1.10)
        m.cylinder(0.035,0.04,(k.x,k.y,k.z),steel,segments=24,axis=(math.cos(math.radians(ta)),math.sin(math.radians(ta)),0))
        rl=P(ta-math.degrees(0.35/wall),wall+0.03,LD+1.30)
        m.cylinder(0.012,0.95,(rl.x,rl.y,rl.z),steel,segments=12)
        hh=P(ta-math.degrees(0.35/wall),wall+0.07,LD+1.62)
        m.cylinder(0.035,0.24,(hh.x,hh.y,hh.z-0.10),steel,segments=16)
        m.cylinder(0.055,0.02,(hh.x,hh.y,hh.z+0.035),steel,segments=24)
        m.build(col,uv_scale=1.0,smooth_angle=40)
    R[label]={'basins':len(spots),'old_head_parts':len(old_head),'tray':bool(tray)}
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('BATHS',json.dumps(R))
