"""Resolve floating and interpenetrating objects found by audit_overlap_float.py.
  1 deck seating : any hierarchy whose base is 3-60 mm above a deck drops onto it
  2 gravity      : props with a gap < 0.30 m drop onto what is under them,
                   carrying whatever rests on them
  3 re-seating   : props stranded in mid-air move to the nearest clear table/counter
  4 push-out     : interpenetrating props move out along the surface normal
Loops against a fresh audit until clean. Log: recovery_review/resolve_log.json"""
import bpy, json, math
from mathutils import Vector
ROOT='/media/rhy/data/OpenAirShipsBlender/'
AUDIT=ROOT+'audit_overlap_float.py'
CX,CY=0.923723,0.925320
DECKS=(-12.209,-15.3734)
SOFT=(('Pillows','Sofa'),)
TOPS=('Table','Counter','Island','Sideboard','Console','Desk','Cabinet','Dresser','Credenza','Buffet',
      'Worktop','Dining','Kitchen','Bar','Commode','Nightstand')
NOT_TOPS=('Chair','Stool','Sofa','Bed','Ottoman','Pillow','Floor','Deck','Carpet','Rug','Runner','Exterior')
LOG=[]
scn=bpy.context.scene
def run_audit():
    ns={'__name__':'__main__'}
    exec(compile(open(AUDIT).read(),AUDIT,'exec'),ns)
    return ns['R'],ns['G'],ns['owner']
def move(name, d, why):
    o=bpy.data.objects[name]; o.location+=d
    LOG.append({'obj':name,'d':[round(x,4) for x in d],'why':why})
def dg(): 
    bpy.context.view_layer.update(); return bpy.context.evaluated_depsgraph_get()
def support_of(n, G, owner, D):
    g=G[n]; zmin=g['bb'][2]; low=[v for v in g['V'] if v.z<zmin+0.02]; low=low[::max(1,len(low)//30)]
    cnt={}
    for v in low:
        o=Vector((v.x,v.y,v.z+0.003))
        for _ in range(6):
            h,l,nn,i,ob,mw=scn.ray_cast(D,o,Vector((0,0,-1)),distance=1.5)
            if not h: break
            r=owner.get(ob.name,ob.name)
            if r==n: o=l-Vector((0,0,0.0005)); continue
            cnt[r]=cnt.get(r,0)+1; break
    return max(cnt,key=cnt.get) if cnt else None
def dependents(G, owner, D):
    dep={}
    for n,g in G.items():
        if g['kind'] not in ('prop',): continue
        s=support_of(n,G,owner,D)
        if s: dep.setdefault(s,[]).append(n)
    return dep
def move_tree(n, d, why, dep, seen):
    if n in seen: return
    seen.add(n); move(n,d,why)
    for q in dep.get(n,[]): move_tree(q,d,'carried with '+n,dep,seen)

for it in range(4):
    R,G,owner=run_audit(); D=dg()
    acted=0
    # 1 deck seating (all kinds except floor coverings and the hull)
    if it==0:
        dep=dependents(G,owner,D)
        for n,g in G.items():
            if g['kind']=='cover' or n.startswith('Airship'): continue
            for Z in DECKS:
                gap=g['bb'][2]-Z
                if 0.003<gap<0.060:
                    low=[v for v in g['V'] if v.z<g['bb'][2]+0.004][::5]
                    ok=0
                    for v in low[:40]:
                        h,l,nn,i,ob,mw=scn.ray_cast(D,Vector((v.x,v.y,v.z-0.0005)),Vector((0,0,-1)),distance=0.08)
                        if h and abs(l.z-Z)<0.004: ok+=1
                    if ok>=max(1,len(low[:40])//3):
                        move_tree(n,Vector((0,0,-(gap-0.0005))),'deck seating %.3f'%gap,dep,set()); acted+=1
                    break
        if acted: continue
    dep=dependents(G,owner,D)
    # patio assembly moves as one piece, by its legs
    legs=[f for f in R['floating'] if f['obj'].startswith('Patio Table - Splayed Leg') and f['gap']]
    patio_done=False
    if legs:
        gp=min(f['gap'] for f in legs)-0.0005
        col=bpy.data.collections.get('06 - Patio Table and Iced Drink')
        for o in col.all_objects:
            if o.parent is None: move(o.name,Vector((0,0,-gp)),'patio assembly on its legs')
        patio_done=True; acted+=1
    moved=set()
    # 2 gravity, bottom-up
    for f in sorted(R['floating'],key=lambda f:f['z']):
        n=f['obj']
        if n in moved or (patio_done and n in [o.name for o in bpy.data.collections['06 - Patio Table and Iced Drink'].all_objects]): continue
        if f['gap'] is not None and f['gap']<0.30:
            move_tree(n,Vector((0,0,-(f['gap']-0.0008))),'gravity %.3f onto %s'%(f['gap'],f.get('on')),dep,moved); acted+=1
    # 3 re-seat mid-air items on the nearest clear tabletop
    for f in R['floating']:
        n=f['obj']
        if n in moved or (f['gap'] is not None and f['gap']<0.30): continue
        if patio_done and 'Patio' in ' '.join(f['cols']) : continue
        g=G[n]; bb=g['bb']; hx=(bb[3]-bb[0])/2; hy=(bb[4]-bb[1])/2; hz=bb[5]-bb[2]
        c=Vector(((bb[0]+bb[3])/2,(bb[1]+bb[4])/2)); zmin=bb[2]
        best=None
        for ri in range(0,36):
            rr=ri*0.1
            for k in range(max(1,int(2*math.pi*rr/0.1))):
                a=2*math.pi*k/max(1,int(2*math.pi*rr/0.1))
                q=c+Vector((math.cos(a),math.sin(a)))*rr
                h,l,nn,i,ob,mw=scn.ray_cast(D,Vector((q.x,q.y,zmin+0.25)),Vector((0,0,-1)),distance=1.3)
                if not h or nn.z<0.95: continue
                sn=owner.get(ob.name,ob.name)
                if sn==n or any(k_ in sn for k_ in NOT_TOPS) or not any(k_ in sn for k_ in TOPS): continue
                if min(abs(l.z-Z) for Z in DECKS)<0.40: continue
                zs=l.z; good=True
                for dx,dy in ((-hx,-hy),(hx,-hy),(-hx,hy),(hx,hy),(0,0)):
                    p=Vector((q.x+dx*1.15,q.y+dy*1.15,zs+hz+0.06))
                    h2,l2,n2,i2,ob2,mw2=scn.ray_cast(D,p,Vector((0,0,-1)),distance=hz+0.2)
                    if not h2: good=False; break
                    if owner.get(ob2.name,ob2.name)==n: 
                        h2,l2,n2,i2,ob2,mw2=scn.ray_cast(D,l2-Vector((0,0,0.001)),Vector((0,0,-1)),distance=hz+0.2)
                        if not h2: good=False; break
                    if owner.get(ob2.name,ob2.name)!=sn or abs(l2.z-zs)>0.005: good=False; break
                if good: best=(rr,q,zs,sn); break
            if best: break
        if best:
            rr,q,zs,sn=best
            move_tree(n,Vector((q.x-c.x,q.y-c.y,zs-zmin+0.0008)),'re-seated on %s (%.2f m away)'%(sn,rr),dep,moved); acted+=1
        else:
            LOG.append({'obj':n,'why':'NO SUPPORT FOUND','gap':f['gap']})
    # 4 push-out
    for ov in R['overlap']:
        a,b=ov['a'],ov['b']
        if any((x in a and y in b) or (y in a and x in b) for x,y in SOFT): continue
        if 'Art' in a or 'Art' in b: continue                    # rehung by the art pass
        pa,pb=G[a]['kind'],G[b]['kind']
        if 'prop' not in (pa,pb): continue
        if pa=='prop' and pb=='prop':
            va=(G[a]['bb'][3]-G[a]['bb'][0])*(G[a]['bb'][4]-G[a]['bb'][1]); vb=(G[b]['bb'][3]-G[b]['bb'][0])*(G[b]['bb'][4]-G[b]['bb'][1])
            mover,fixed=(a,b) if va<vb else (b,a)
        else: mover,fixed=(a,b) if pa=='prop' else (b,a)
        if mover in moved: continue
        M,F=G[mover],G[fixed]; worst=None
        for v in M['V'][::max(1,len(M['V'])//600)]:
            if not(F['bb'][0]<v.x<F['bb'][3] and F['bb'][1]<v.y<F['bb'][4] and F['bb'][2]<v.z<F['bb'][5]): continue
            loc,nrm,idx,dist=F['bvh'].find_nearest(v)
            if loc is None: continue
            if (v-loc).dot(nrm)<0 and (worst is None or dist>worst[0]): worst=(dist,nrm.copy())
        if worst:
            d=worst[1]
            if abs(d.z)<0.5: d=Vector((d.x,d.y,0)).normalized()
            else: d=Vector((0,0,1 if d.z>0 else -1))
            move_tree(mover,d*(worst[0]+0.004),'push out of %s'%fixed,dep,moved); acted+=1
    if not acted: break
R,G,owner=run_audit()
json.dump({'log':LOG,'remaining':R},open(ROOT+'recovery_review/resolve_log.json','w'),indent=1)
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('RESOLVE OK moves',len(LOG),'floating left',len(R['floating']),'overlap left',len(R['overlap']))
