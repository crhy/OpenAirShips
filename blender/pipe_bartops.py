"""Thrust-pipe bartops restored (rhY: 'what happened to the bar table we had before mounted on the
thrust pipe' + 'same bar on other side'): a quartz bartop hugging the core-facing nose of each
thrust pipe that bounds the laundry bay (piers 315 and 360), on chrome legs, with bar stools.
Built from the original folding-table recipe (build_laundry_issue22.py). Re-runnable."""
import bpy, math, sys
from mathutils import Vector, Matrix
ROOT='/media/rhy/data/OpenAirShipsBlender/'; sys.path.insert(0,ROOT); import interior_lib as L, glb_lib as G
CX,CY=0.923723,0.925320; LD=-15.3734; TOP=LD+0.92      # the original bench-height bartop
col=bpy.data.collections['Laundry and Utility']
scn=bpy.context.scene; dg=bpy.context.evaluated_depsgraph_get()
def face_r(b,z):
    a=math.radians(b); d=Vector((math.cos(a),math.sin(a),0)); o=Vector((CX,CY,z))+d*12.0
    for _ in range(8):
        h,l,n,i,ob,_=scn.ray_cast(dg,o,d,distance=16.0)
        if not h: return None
        if ob.name=='Airship - Complete Exterior': return math.hypot(l.x-CX,l.y-CY)
        o=l+d*0.003
    return None
quartz=L.solid_mat('Pipe Bar - White Quartz',(0.95,0.95,0.94,1),roughness=0.2,coat=0.35)
chrome=L.solid_mat('Pipe Bar - Chrome',(0.85,0.86,0.88,1),roughness=0.08,metallic=1.0)
for o in [o for o in bpy.data.objects if o.parent is None and o.name.startswith(('Laundry - Pipe Bar','Laundry - Pipe Bar Stool'))]: G.remove_tree(o.name)
out={}
tmpl=next((o for o in bpy.data.objects if o.parent is None and ' - Bar Stool ' in o.name),None)
for pier,side,tag in ((315.0,1,'West'),(360.0,-1,'East')):
    prof=[]
    for i in range(0,36):
        b=pier+side*(0.90+i*0.25)       # start clear of the partition wall
        rf=face_r(b,TOP-0.03)
        if rf and 14.9<rf<24.0: prof.append((b,rf))
    if len(prof)<4: out[tag]='no pipe face found'; continue
    m=L.Mesh('Laundry - Pipe Bar %s'%tag)
    before=m._begin(); rings=[]
    nP=len(prof)
    for i,(b,rf) in enumerate(prof):
        a=math.radians(b); ca,sa=math.cos(a),math.sin(a)
        # issue #25: flat top right into the pipe; ends taper smoothly back to the pipe
        t=min(1.0,i/4.0,(nP-1-i)/4.0); depth=0.06+0.84*(0.5-0.5*math.cos(math.pi*t))
        rings.append([m.bm.verts.new((CX+r*ca,CY+r*sa,z)) for r,z in ((rf+0.02,TOP-0.06),(rf-depth,TOP-0.06),(rf-depth,TOP),(rf+0.02,TOP))])
    for i in range(len(rings)-1):
        a2,b2=rings[i],rings[i+1]
        for k in range(4):
            j=(k+1)%4
            try: m.bm.faces.new((a2[k],b2[k],b2[j],a2[j]))
            except ValueError: pass
    for cap,rev in ((rings[0],True),(rings[-1],False)):
        try: m.bm.faces.new(tuple(reversed(cap)) if rev else tuple(cap))
        except ValueError: pass
    m._finish(before,quartz)
    for i in range(0,len(prof),max(1,len(prof)//3)):
        b,rf=prof[i]; p=L.P(b,rf-0.55,LD)
        m.cylinder(0.022,TOP-0.06-LD,(p[0],p[1],LD+(TOP-0.06-LD)/2),chrome,segments=16)
        m.cylinder(0.12,0.012,(p[0],p[1],LD+0.006),chrome,segments=24)
    m.build(col,uv_scale=1.0,smooth_angle=35)
    # stools on the room side, facing the bar
    n=0
    if False:   # the pipe flares out beneath the ledge: stand-up drink rail, no stools
        for f in (0.2,0.5,0.8):
            b,rf=prof[int(f*(len(prof)-1))]
            spot=L.P(b,rf-1.02,LD); face=Vector(L.P(b,rf,LD))
            root=bpy.data.objects.new('Laundry - Pipe Bar Stool %s %d'%(tag,n+1),None); col.objects.link(root)
            d2=(face-Vector(spot)).xy.normalized(); yaw=math.atan2(d2.y,d2.x)-math.pi/2
            s0=tmpl.matrix_world.to_scale()[0]*0.66/0.77       # counter-height seat for the 0.92 m top
            M_new=Matrix.Translation(spot)@Matrix.Rotation(yaw,4,'Z')@Matrix.Scale(s0,4)
            root.matrix_world=M_new; bpy.context.view_layer.update()
            T0=M_new@Matrix.Scale(1.0/tmpl.matrix_world.to_scale()[0],4)@Matrix.Translation(-tmpl.matrix_world.translation)
            for mm in G.hier(tmpl):
                if mm.type!='MESH': continue
                d=mm.copy(); col.objects.link(d); d.parent=None
                rel=tmpl.matrix_world.inverted()@mm.matrix_world
                d.matrix_world=M_new@rel
                d.parent=root; d.matrix_parent_inverse=root.matrix_world.inverted()
            n+=1
    out[tag]={'stations':len(prof),'bearings':(round(prof[0][0],1),round(prof[-1][0],1)),'r':(round(min(r for b,r in prof),2),round(max(r for b,r in prof),2)),'stools':n}
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('PIPEBARS',out)
