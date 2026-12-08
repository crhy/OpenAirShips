"""Scene-wide audit: floating props and interpenetrating objects.
Groups objects into top-level hierarchies, builds one BVH per hierarchy, and
  * floating: bottom samples ray-cast down; nearest support gap > 8 mm
  * overlap : vertices of A inside closed B, deeper than 15 mm
Writes recovery_review/audit_of.json."""
import bpy, json, math, sys
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT='/media/rhy/data/OpenAirShipsBlender/'
EXCL_COL=('_Asset Templates','PH Template','90 - Environment','Hero Cameras','Tour Cameras')
ARCH=('Floor','Wall','Ceiling','Deck','Exterior','Staircase','Hull','Glazing','Partition','Column',
      'Duct','Thruster','Slab','Airship','Shell','Window','Landing','Railing','Joinery','Bore','Pier',
      'Envelope','Frame Ring','Balustrade','Soffit','Cove','Plinth')
COVER=('Carpet','Rug','Runner','Persian')
HANG=('Art','Frame','Photo','Mirror','Television','Screen','Pendant','Chandelier','Sconce','Shelf',
      'Shelving','Curtain','Sign','Clock','Light','Lamp','Speaker','Monitor','Vent','Hook','Towel','Cabinet Wall',
      'Rail','Standing Desk','Diffuser','Canopy','Planter Wall','Bottle','Goblet')
dg=bpy.context.evaluated_depsgraph_get(); scn=bpy.context.scene
def excluded(o):
    cs=o.users_collection
    return (not cs) or all(any(c.name.startswith(e) for e in EXCL_COL) for c in cs)
roots=[o for o in bpy.data.objects if o.parent is None and o.type in ('MESH','EMPTY') and not excluded(o)
       and o.visible_get()]
def members(r):
    out=[]; st=[r]
    while st:
        c=st.pop(); st.extend(c.children)
        if c.type=='MESH' and c.visible_get(): out.append(c)
    return out
G={}
owner={}
for r in roots:
    ms=members(r)
    if not ms: continue
    V=[];F=[]
    for m in ms:
        ev=m.evaluated_get(dg); me=ev.to_mesh()
        if me is None: continue
        me.calc_loop_triangles(); base=len(V); mw=m.matrix_world
        V.extend(mw@v.co for v in me.vertices)
        F.extend(tuple(base+i for i in t.vertices) for t in me.loop_triangles)
        ev.to_mesh_clear(); owner[m.name]=r.name
    if len(F)<4: continue
    xs=[v.x for v in V]; ys=[v.y for v in V]; zs=[v.z for v in V]
    bb=(min(xs),min(ys),min(zs),max(xs),max(ys),max(zs))
    big=max(bb[3]-bb[0],bb[4]-bb[1])>4.5 or bb[5]-bb[2]>3.2
    kind='cover' if any(k in r.name for k in COVER) else ('arch' if big or any(k in r.name for k in ARCH) else
          ('hang' if any(k in r.name for k in HANG) else 'prop'))
    G[r.name]={'bvh':BVHTree.FromPolygons(V,F,epsilon=0.0),'V':V,'bb':bb,'kind':kind,
               'cols':[c.name for c in r.users_collection]}
print('AUDIT roots',len(G))
R={'floating':[],'overlap':[]}
# ---- floating -----------------------------------------------------------------
for n,g in G.items():
    if g['kind'] not in ('prop',): continue
    zmin=g['bb'][2]
    low=[v for v in g['V'] if v.z<zmin+0.02]
    step=max(1,len(low)//60); low=low[::step]
    best=None; hitname=None
    for v in low:
        o=Vector((v.x,v.y,v.z+0.003))
        for _ in range(6):
            h,l,nn,i,ob,mw=scn.ray_cast(dg,o,Vector((0,0,-1)),distance=3.0)
            if not h: break
            if owner.get(ob.name)==n: o=l-Vector((0,0,0.0005)); continue
            gap=v.z-l.z
            if best is None or gap<best: best=gap; hitname=ob.name
            break
    if best is None: R['floating'].append({'obj':n,'gap':None,'z':round(zmin,3),'cols':g['cols']})
    elif best>0.008: R['floating'].append({'obj':n,'gap':round(best,3),'on':hitname,'z':round(zmin,3),'cols':g['cols']})
# ---- overlaps -----------------------------------------------------------------
names=list(G)
def inside(bvh,p):
    # parity along +Z and +X; both must agree
    cnt=[]
    for d in (Vector((0,0,1)),Vector((1,0,0))):
        o=p.copy(); c=0
        for _ in range(40):
            loc,nrm,idx,dist=bvh.ray_cast(o,d,60.0)
            if loc is None: break
            c+=1; o=loc+d*1e-4
        cnt.append(c%2==1)
    return all(cnt)
for i,a in enumerate(names):
    A=G[a]
    for b in names[i+1:]:
        B=G[b]
        if A['kind'] in ('arch',) and B['kind'] in ('arch',): continue
        if 'cover' in (A['kind'],B['kind']) and 'arch' in (A['kind'],B['kind']): continue
        ov=[min(A['bb'][k+3],B['bb'][k+3])-max(A['bb'][k],B['bb'][k]) for k in range(3)]
        if min(ov)<=0.015: continue
        if not A['bvh'].overlap(B['bvh']): continue
        worst=None
        for (P,Q,qn) in ((A,B,b),(B,A,a)):
            if Q['kind']=='cover': continue      # feet pressing into rug pile is fine
            pts=[v for v in P['V'] if Q['bb'][0]<v.x<Q['bb'][3] and Q['bb'][1]<v.y<Q['bb'][4] and Q['bb'][2]<v.z<Q['bb'][5]]
            pts=pts[::max(1,len(pts)//250)]
            deep=0.0; n_in=0
            for p in pts:
                if inside(Q['bvh'],p):
                    d=(Q['bvh'].find_nearest(p)[3]) or 0.0
                    if d>0.015: n_in+=1; deep=max(deep,d)
            if n_in>=3 and (worst is None or deep>worst[0]): worst=(round(deep,3),n_in)
        if worst:
            R['overlap'].append({'a':a,'ka':A['kind'],'b':b,'kb':B['kind'],'depth':worst[0],'n':worst[1],
                                 'cols':sorted(set(A['cols']+B['cols']))})
R['overlap'].sort(key=lambda d:-d['depth'])
R['floating'].sort(key=lambda d:-(d['gap'] or 99))
json.dump(R,open(ROOT+'recovery_review/audit_of.json','w'),indent=1)
print('AUDIT OK floating',len(R['floating']),'overlap',len(R['overlap']))
