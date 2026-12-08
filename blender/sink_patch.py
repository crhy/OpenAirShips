"""Fill the part of each worktop opening that the sink slab doesn't cover (opening had been
centred on the slab's vertex centroid, which the ribbed drainer pulls off-centre)."""
import bpy, math, sys, json
from mathutils import Vector
ROOT='/media/rhy/data/OpenAirShipsBlender/'; sys.path.insert(0,ROOT); import interior_lib as L, glb_lib as G
CX,CY=0.923723,0.925320
R={}
for run_name,sink_name,col in (('Lower Kitchen - Counter Run','Lower Kitchen - Inset Sink','Kitchen'),('Upper Kitchen - Counter Run','Kitchen - Inset Sink','04 - Kitchen')):
    run=bpy.data.objects[run_name]; a=math.radians(run['sink_a'])
    tdir=Vector((-math.sin(a),math.cos(a),0)); rdir=Vector((math.cos(a),math.sin(a),0))
    root=bpy.data.objects[sink_name]
    SV=[m.matrix_world@v.co for m in G.hier(root) if m.type=='MESH' and 'Sink6' in m.name for v in m.data.vertices]
    sc=sum(SV,Vector())/len(SV)
    ht=max(abs((v-sc).dot(tdir)) for v in SV)-0.035; hr=max(abs((v-sc).dot(rdir)) for v in SV)-0.035
    o_t=(-ht,ht); o_r=(-hr,hr)                                   # opening, about the centroid
    ts=[(v-sc).dot(tdir) for v in SV]; rs=[(v-sc).dot(rdir) for v in SV]
    s_t=(min(ts)+0.01,max(ts)-0.01); s_r=(min(rs)+0.01,max(rs)-0.01)   # what the slab really covers
    wm=bpy.data.materials['Kitchen - White Worktop']
    wz=[ (run.matrix_world@v.co).z for p in run.data.polygons if run.material_slots[p.material_index].material==wm for v in (run.data.vertices[i] for i in p.vertices)]
    top,bot=max(wz),min(wz)
    nm=run_name+' Worktop Patch'; G.remove_tree(nm)
    m=L.Mesh(nm); n=0
    strips=[]
    if o_t[0]<s_t[0]: strips.append(((o_t[0],s_t[0]),o_r))
    if o_t[1]>s_t[1]: strips.append(((s_t[1],o_t[1]),o_r))
    if o_r[0]<s_r[0]: strips.append(((max(o_t[0],s_t[0]),min(o_t[1],s_t[1])),(o_r[0],s_r[0])))
    if o_r[1]>s_r[1]: strips.append(((max(o_t[0],s_t[0]),min(o_t[1],s_t[1])),(s_r[1],o_r[1])))
    for (t0,t1),(r0,r1) in strips:
        if t1-t0<0.005 or r1-r0<0.005: continue
        c=sc+tdir*((t0+t1)/2)+rdir*((r0+r1)/2)
        m.box((r1-r0+0.002,t1-t0+0.002,top-bot),(c.x,c.y,(top+bot)/2),wm,yaw=a); n+=1
    if n: m.build(bpy.data.collections[col],uv_scale=1.0,smooth_angle=30)
    R[run_name]={'strips':n,'opening_t':[round(x,3) for x in o_t],'slab_t':[round(x,3) for x in s_t]}
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('PATCH',json.dumps(R))
