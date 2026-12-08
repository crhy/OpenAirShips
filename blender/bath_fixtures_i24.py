"""Issue #24: 'Still bathroom sink / counter occlusions. Also need better sink fixtures.'
 - vessel basins lifted to SIT ON the vanity top (were sunk into it; only the rims showed)
 - old spike-like faucet parts removed from the fittings mesh
 - a proper chrome vessel mixer per basin: base, tall column, swept gooseneck spout turning down
   over the bowl, aerator, side lever. Re-runnable."""
import bpy, bmesh, math, sys
from mathutils import Vector, Matrix
ROOT='/media/rhy/data/OpenAirShipsBlender/'
if ROOT not in sys.path: sys.path.insert(0, ROOT)
import interior_lib as L, glb_lib as G
CX,CY=0.923723,0.925320
chrome=L.solid_mat('Bath - Mirror Chrome',(0.92,0.92,0.93,1),roughness=0.05,metallic=1.0)
R={}
def parts(o):
    mw=o.matrix_world; mats=[s.material.name if s.material else '' for s in o.material_slots]
    bm=bmesh.new(); bm.from_mesh(o.data); seen=set(); ps=[]
    for f0 in bm.faces:
        if f0.index in seen: continue
        q=[f0]; seen.add(f0.index); fs=[]
        while q:
            f=q.pop(); fs.append(f)
            for e in f.edges:
                for g in e.link_faces:
                    if g.index not in seen: seen.add(g.index); q.append(g)
        vs=[mw@v.co for f in fs for v in f.verts]
        lo=Vector([min(p[i] for p in vs) for i in range(3)]); hi=Vector([max(p[i] for p in vs) for i in range(3)])
        ps.append({'fs':fs,'m':mats[fs[0].material_index],'lo':lo,'hi':hi,'c':(lo+hi)/2,'s':hi-lo})
    return bm, ps

def tube(mesh, path, radius, mat, seg=18):
    before=mesh._begin(); rings=[]
    for i,p in enumerate(path):
        t=(path[min(i+1,len(path)-1)]-path[max(i-1,0)]).normalized()
        a=Vector((0,0,1)) if abs(t.z)<0.9 else Vector((1,0,0))
        u=t.cross(a).normalized(); v=t.cross(u).normalized()
        rings.append([mesh.bm.verts.new(p+(u*math.cos(2*math.pi*k/seg)+v*math.sin(2*math.pi*k/seg))*radius) for k in range(seg)])
    for a_,b_ in zip(rings,rings[1:]):
        for k in range(seg):
            j=(k+1)%seg
            try: mesh.bm.faces.new((a_[k],b_[k],b_[j],a_[j]))
            except ValueError: pass
    for cap,rev in ((rings[0],True),(rings[-1],False)):
        try: mesh.bm.faces.new(tuple(reversed(cap)) if rev else tuple(cap))
        except ValueError: pass
    return mesh._finish(before, mat)

for label in ('Forward','Aft'):
    fit=bpy.data.objects['Lower Deck - Bathroom %s Fittings'%label]
    vb=bpy.data.objects.get('Bathroom %s - Vessel Basins'%label)
    if not vb: continue
    bm,ps=parts(fit)
    spots=[Vector(s) for s in fit.get('basin_spots',[])]
    tops=[p for p in ps if p['m']=='LD - Pale Marble' and p['s'].z<0.08 and any((Vector((s.x,s.y,0))-Vector((p['c'].x,p['c'].y,0))).length<1.3 for s in spots)]
    if not tops or not spots: bm.free(); continue
    top=max(tops,key=lambda p:p['s'].x*p['s'].y); ztop=top['hi'].z
    # old faucets / spikes: chrome or white parts standing up behind the basins, above the top
    dead=[p for p in ps if p['lo'].z>ztop-0.02 and max(p['s'].x,p['s'].y,p['s'].z)<0.40
          and p['m'] in ('LD - Polished Chrome','LD - Sanitary White','Bath - Brushed Steel')
          and any((Vector((s.x,s.y,0))-Vector((p['c'].x,p['c'].y,0))).length<0.45 for s in spots)]
    if dead:
        bmesh.ops.delete(bm,geom=list({f for p in dead for f in p['fs']}),context='FACES')
        bm.to_mesh(fit.data); fit.data.update()
    bm.free()
    # basins onto the top
    V=[vb.matrix_world@v.co for v in vb.data.vertices]
    dz=ztop+0.001-min(v.z for v in V)
    vb.location.z+=dz
    # wall direction: from the vanity-top centre toward the wall = away from the room's open side;
    # the medicine cabinet hangs on that wall
    cab=bpy.data.objects.get('Bathroom %s - Medicine Cabinet'%label)
    wall=(cab.matrix_world.translation if cab else top['c'])
    nm='Bathroom %s - Vessel Mixers'%label; G.remove_tree(nm); m=L.Mesh(nm)
    for s in spots:
        base=Vector((s.x,s.y,ztop))
        d=Vector((wall.x-s.x,wall.y-s.y,0)); d=d.normalized() if d.length>1e-6 else Vector((1,0,0))
        fwd=-d                                   # from the tap toward the bowl
        o=base+d*0.27                            # just behind the basin rim
        m.cylinder(0.028,0.018,(o.x,o.y,ztop+0.009),chrome,segments=32)
        H=0.26; rc=0.09
        path=[o+Vector((0,0,0.018+H*k/10)) for k in range(11)]
        cen=o+fwd*rc+Vector((0,0,0.018+H))
        for k in range(1,17):
            t=math.pi*k/16
            path.append(cen-fwd*rc*math.cos(t)+Vector((0,0,rc*math.sin(t))))
        end=path[-1]
        path+= [end-Vector((0,0,0.03))]
        tube(m,path,0.012,chrome)
        m.cylinder(0.016,0.022,(path[-1].x,path[-1].y,path[-1].z-0.008),chrome,segments=24)   # aerator
        side=Vector((-d.y,d.x,0))
        lv=o+Vector((0,0,0.018+0.16))+side*0.03
        tube(m,[lv, lv+side*0.02+Vector((0,0,0.01)), lv+side*0.075+fwd*0.02+Vector((0,0,0.035))],0.006,chrome)
    m.build(vb.users_collection[0],uv_scale=1.0,smooth_angle=45)
    R[label]={'top_z':round(ztop,3),'basins_raised_by':round(dz,3),'old_faucet_parts_removed':len(dead),'mixers':len(spots)}
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('BATHFIX',R)
