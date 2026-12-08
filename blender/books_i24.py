"""Issue #24: 'Books need to be improved.' Every flat-coloured box book in the two library bookcases is
replaced by a real textured book (Poly Haven CC0: decorative_book_set_01 softcovers/hardcovers +
book_encyclopedia_set_01), fitted to the same box: same height, depth and thickness, spine facing the
room. The bookcase carcass keeps its joinery. Re-runnable (box books are stored as data on first run)."""
import bpy, bmesh, math, sys, random, json
from mathutils import Vector, Matrix
ROOT='/media/rhy/data/OpenAirShipsBlender/'
if ROOT not in sys.path: sys.path.insert(0, ROOT)
import glb_lib as G
random.seed(2424)
T1=bpy.data.collections['PH Template - decorative_book_set_01']
T2=bpy.data.collections['PH Template - book_encyclopedia_set_01']
cands=[o for o in T1.objects if o.type=='MESH' and (o.name.startswith('book_') or o.name.startswith('catalogue_hardcover')) and o.dimensions.x>=0.017]
cands+=[o for o in T2.objects if o.type=='MESH']
# spine side of the templates: page-edge ('paper') faces point away from the spine
enc=[o for o in T2.objects if o.type=='MESH'][0]
mi={i for i,m in enumerate(enc.data.materials) if m and 'paper' in m.name}
ys=[p.normal.y for p in enc.data.polygons if p.material_index in mi and abs(p.normal.y)>0.9]
spine_sign=-1.0 if sum(ys)>0 else 1.0            # template spine is on this side of local Y
def local_box(o):
    V=[v.co for v in o.data.vertices]
    lo=Vector([min(p[i] for p in V) for i in range(3)]); hi=Vector([max(p[i] for p in V) for i in range(3)])
    return lo,hi
R={}
for bc_name in ('Lower Deck - Library Bookcase West','Lower Deck - Library Bookcase East'):
    bc=bpy.data.objects[bc_name]; mw=bc.matrix_world
    G.remove_tree(bc_name+' Books')
    stored=bc.get('i24_books')
    if stored:
        boxes=json.loads(stored)
    else:
        mats=[s.material.name if s.material else '' for s in bc.material_slots]
        bookm={i for i,m in enumerate(mats) if m.startswith('LD - Book')}
        panel=[mw@v.co for p in bc.data.polygons if 'Back Panel' in mats[p.material_index] for v in [bc.data.vertices[i] for i in p.vertices]]
        bm=bmesh.new(); bm.from_mesh(bc.data); seen=set(); boxes=[]; dead=[]
        for f0 in bm.faces:
            if f0.index in seen or f0.material_index not in bookm: continue
            q=[f0]; seen.add(f0.index); fs=[]
            while q:
                f=q.pop(); fs.append(f)
                for e in f.edges:
                    for g in e.link_faces:
                        if g.index not in seen and g.material_index in bookm: seen.add(g.index); q.append(g)
            dead+=fs
            V=list({v for f in fs for v in f.verts}); W=[mw@v.co for v in V]
            c=sum(W,Vector())/len(W)
            axes=[]
            for f in fs:
                n=(mw.to_3x3()@f.normal).normalized()
                if all(abs(n.dot(a))<0.9 for a in axes): axes.append(n)
            if len(axes)<3: continue
            up=max(axes,key=lambda a:abs(a.z)); up=up if up.z>0 else -up
            hor=[a for a in axes if a is not up and abs(a.z)<0.5][:2]
            if len(hor)<2: continue
            ext=[max((w-c).dot(a) for w in W)-min((w-c).dot(a) for w in W) for a in hor]
            ti=0 if ext[0]<ext[1] else 1
            thick,depth=hor[ti],hor[1-ti]
            near=min(panel,key=lambda p:(p-c).length) if panel else c-depth
            spine=depth if (c-near).dot(depth)>0 else -depth
            H=max((w-c).dot(up) for w in W)-min((w-c).dot(up) for w in W)
            zb=min(w.z for w in W)
            boxes.append({'c':list(c),'zb':zb,'t':list(thick),'s':list(spine),'T':ext[ti],'D':ext[1-ti],'H':H})
        bmesh.ops.delete(bm,geom=dead,context='FACES')
        loose=[v for v in bm.verts if not v.link_faces]; bmesh.ops.delete(bm,geom=loose,context='VERTS')
        bm.to_mesh(bc.data); bm.free(); bc.data.update()
        bc['i24_books']=json.dumps(boxes)
    col=bc.users_collection[0]
    root=bpy.data.objects.new(bc_name+' Books',None); col.objects.link(root)
    for k,b in enumerate(boxes):
        t=random.choice(cands); lo,hi=local_box(t)
        sx=b['T']/max(1e-4,hi.x-lo.x); sy=b['D']*0.97/max(1e-4,hi.y-lo.y); sz=b['H']/max(1e-4,hi.z-lo.z)
        spine=Vector(b['s']); th=Vector(b['t']); up=Vector((0,0,1))
        yax=spine*spine_sign                       # template +Y axis in world
        xax=yax.cross(up).normalized()
        M=Matrix(((xax.x,yax.x,0,0),(xax.y,yax.y,0,0),(0,0,1,0),(0,0,0,1)))
        c=Vector(b['c'])
        lc=Vector(((lo.x+hi.x)/2,(lo.y+hi.y)/2,lo.z))
        ob=bpy.data.objects.new('%s Book %03d'%(bc_name.split(' - ')[1],k),t.data); col.objects.link(ob)
        ob.matrix_world=Matrix.Translation((c.x,c.y,b['zb']))@M@Matrix.Diagonal((sx,sy,sz,1))@Matrix.Translation(-lc)
        ob.parent=root; ob.matrix_parent_inverse=root.matrix_world.inverted()
    R[bc_name]=len(boxes)
bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('BOOKS',R,'templates',len(cands),'spine_sign',spine_sign)
