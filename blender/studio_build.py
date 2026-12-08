"""Music studio (main deck bay 337.5), rhY: real instruments, lose the platform. Old primitive
'Studio - Room' removed; grand piano near the glass with its keyboard to the room, drum kit on
the rug, 1967 Baldwin bass on its stand, cello resting on the floor, violin on a tall side table.
Re-runnable."""
import bpy, bmesh, math, sys, json
from mathutils import Vector, Matrix
ROOT='/media/rhy/data/OpenAirShipsBlender/'; sys.path.insert(0,ROOT); import interior_lib as L, glb_lib as G
CX,CY=0.923723,0.925320; MF=-12.209; BAY=337.5
INC=ROOT+'assets/sketchfab/incoming/'
col=bpy.data.collections['09 - Music Studio']
def P(a,r,z=0.0): a=math.radians(a); return Vector((CX+r*math.cos(a),CY+r*math.sin(a),z))
def pts(o): return [m.matrix_world@v.co for m in G.hier(o) if m.type=='MESH' for v in m.data.vertices]
R={}
G.remove_tree('Studio - Room')
for o in [o for o in list(col.objects) if o.parent is None and o.name.startswith('Studio - ')]: G.remove_tree(o.name)
rug=bpy.data.objects.get('Main Floor - Quiet Lounge Carpet')
if rug and not rug.get('floor_fixed'):
    rug.location.z+=MF-min(p.z for p in pts(rug)); rug['floor_fixed']=True
room_c=P(BAY,21.0)
def put(path,keep,name,bear,r,face_to,front_local=(0,-1),size=None,axis='max',credit=''):
    root,ext=G.import_parts(path,keep,name,col,credit)
    s=1.0
    if size: s=size/(max(ext) if axis=='max' else ext[{'x':0,'y':1,'z':2}[axis]])
    pos=P(bear,r,MF); d=(face_to-pos).xy.normalized()
    fl=Vector(front_local)
    yaw=math.atan2(d.y,d.x)-math.atan2(fl.y,fl.x)
    root.matrix_world=Matrix.Translation((pos.x,pos.y,MF))@Matrix.Rotation(yaw,4,'Z')@Matrix.Scale(s,4)
    bpy.context.view_layer.update(); root.location.z+=MF-min(p.z for p in pts(root))
    R[name]={'scale':round(s,4),'faces':sum(len(m.data.polygons) for m in G.hier(root) if m.type=='MESH')}
    return root
put(INC+'grand_piano.glb',None,'Studio - Grand Piano',331.0,27.0,room_c,(0,-1),size=2.10,axis='y',
    credit='Grand Piano by Amatsukast (Sketchfab), CC-BY-NC-SA-4.0')
put(INC+'drumset.glb',None,'Studio - Drum Kit',343.5,24.3,room_c,(0,-1),
    credit='Drumset by Andreas.Bauer1 (Sketchfab), CC-BY-4.0')
# bass: strip the scanned floor patch and stray fragments, keep bass + stand
b,ext=G.import_parts(INC+'1967_baldwin_bass.glb',None,'Studio - 1967 Baldwin Bass',col,'1967 Baldwin Bass by joefxoom (Sketchfab), CC-BY-4.0')
for m in [m for m in G.hier(b) if m.type=='MESH']:
    bm=bmesh.new(); bm.from_mesh(m.data); mw=m.matrix_world
    zs=[(mw@v.co).z for v in bm.verts]; z0=min(zs); z1=max(zs)
    H_=z1-z0
    up=[mw@v.co for v in bm.verts if (mw@v.co).z>z0+0.35*H_]
    ax=sum(up,Vector())/len(up)                       # the bass's centre line, seen from above
    def floorish(f):
        c=mw@f.calc_center_median()
        if c.z>z0+0.12*H_: return False
        return (Vector((c.x,c.y))-Vector((ax.x,ax.y))).length>0.16*H_ or c.z<z0+0.02*H_
    dead=[f for f in bm.faces if floorish(f)]
    bmesh.ops.delete(bm,geom=dead,context='FACES')
    # keep only the big connected pieces (bass, stand)
    seen=set(); comps=[]
    for f0 in bm.faces:
        if f0.index in seen: continue
        q=[f0]; seen.add(f0.index); fs=[]
        while q:
            f=q.pop(); fs.append(f)
            for e in f.edges:
                for g in e.link_faces:
                    if g.index not in seen: seen.add(g.index); q.append(g)
        comps.append(fs)
    big=max(len(c) for c in comps)
    bmesh.ops.delete(bm,geom=[f for c in comps if len(c)<0.02*big for f in c],context='FACES')
    bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context='VERTS')
    bm.to_mesh(m.data); bm.free(); m.data.update()
bpy.context.view_layer.update()
V=pts(b); h=max(p.z for p in V)-min(p.z for p in V); s=1.22/h
pos=P(349.0,26.4,MF); d=(room_c-pos).xy.normalized(); yaw=math.atan2(d.y,d.x)+math.pi/2
c=sum(V,Vector())/len(V)
b.matrix_world=Matrix.Translation((pos.x,pos.y,MF))@Matrix.Rotation(yaw,4,'Z')@Matrix.Scale(s,4)@Matrix.Translation((-c.x,-c.y,-min(p.z for p in V)))
R['Studio - 1967 Baldwin Bass']={'scale':round(s,4)}
put(INC+'cello.glb',None,'Studio - Cello',333.5,23.2,P(345,23.2),(1,0),size=1.24,
    credit='Cello by slidon (Sketchfab), CC-BY-4.0')
tb=L.place('side_table_tall_01','Studio - Violin Table',P(327.5,24.0,MF),col=col)
bpy.context.view_layer.update(); top=max(p.z for p in pts(tb)); tc=sum(pts(tb),Vector())/len(pts(tb))
vn=put(INC+'violin.glb',None,'Studio - Violin',327.5,24.0,room_c,(0,1),
    credit='Violin by Virtual Museums of Malopolska (Sketchfab), CC0')
bpy.context.view_layer.update(); V=pts(vn); vc=sum(V,Vector())/len(V)
# lay the violin flat on the table top
ex=[max(p[i] for p in V)-min(p[i] for p in V) for i in range(3)]
if ex[2]>min(ex[0],ex[1]):
    T=Matrix.Translation(vc); vn.matrix_world=T@Matrix.Rotation(math.pi/2,4,'X' if ex[1]<ex[0] else 'Y')@T.inverted()@vn.matrix_world
bpy.context.view_layer.update(); V=pts(vn); vc=sum(V,Vector())/len(V)
vn.location+=Vector((tc.x-vc.x,tc.y-vc.y,top+0.002-min(p.z for p in V)))
json.dump(R,open(ROOT+'recovery_review/studio.json','w'),indent=1)
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('STUDIO OK',json.dumps(R))
