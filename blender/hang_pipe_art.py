"""rhY's 16 famous works on the flank walls above the eight thrust pipes (issue #19),
each as large as the clear wall allows at its true aspect ratio.
Clear area per wall = a 5 cm grid on the wall face: a cell is free when the wall is the
first thing a ray from the room meets, it is above the duct, and below the ceiling.
Re-runnable."""
import bpy, math, json, sys
from mathutils import Vector
ROOT='/media/rhy/data/OpenAirShipsBlender/'
if ROOT not in sys.path: sys.path.insert(0, ROOT)
import interior_lib as L
CX,CY=0.923723,0.925320
LD=-15.3734; CEIL=-12.334
M_TOP,M_DUCT,M_END=0.06,0.08,0.05
Z_MIN=LD+0.55
WORKS=[('Mona Lisa','mona_lisa'),('The Starry Night','starry_night'),
       ('The Scream','the_scream'),('Girl with a Pearl Earring','girl_pearl'),
       ('The Kiss','the_kiss'),('The Birth of Venus','birth_of_venus'),
       ('Guernica','guernica'),('The Persistence of Memory','persistence'),
       ('American Gothic','american_gothic'),('The Night Watch','night_watch'),
       ('Las Meninas','las_meninas'),('The Great Wave off Kanagawa','great_wave'),
       ('Water Lilies','water_lilies'),('The Creation of Adam','creation_of_adam'),
       ('Nighthawks','nighthawks'),('Waterfall (M.C. Escher)','escher_waterfall')]
BAYS=[(22.5,'Bathroom Forward'),(67.5,'Bedroom One'),(112.5,'Lounge'),(157.5,'Kitchen'),
      (202.5,'Bathroom Aft'),(247.5,'Bedroom Two'),(292.5,'Library and Media'),(337.5,'Laundry and Utility')]
R={'art':[]}
for o in list(bpy.data.objects):
    if o.parent is None and o.name.startswith('Art on Pipe Wall - '): bpy.data.objects.remove(o, do_unlink=True)
bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get(); scn=bpy.context.scene
frame_mat=L.solid_mat('Art - Understated Frame',(0.16,0.12,0.09,1),roughness=0.38,coat=0.2)
liner_mat=L.solid_mat('Art - Gilt Liner',(0.62,0.48,0.25,1),roughness=0.35,metallic=0.85)
def art_mat(title,pid):
    nm='Art - %s'%title; m=bpy.data.materials.get(nm)
    if m: bpy.data.materials.remove(m)
    m=bpy.data.materials.new(nm); m.use_nodes=True; nt=m.node_tree; nt.nodes.clear()
    o=nt.nodes.new('ShaderNodeOutputMaterial'); b=nt.nodes.new('ShaderNodeBsdfPrincipled'); t=nt.nodes.new('ShaderNodeTexImage')
    t.image=bpy.data.images.load(ROOT+'textures/art/%s.png'%pid, check_existing=True)
    b.inputs['Roughness'].default_value=0.7
    if 'Specular IOR Level' in b.inputs: b.inputs['Specular IOR Level'].default_value=0.2
    nt.links.new(t.outputs['Color'],b.inputs['Base Color']); nt.links.new(b.outputs['BSDF'],o.inputs['Surface'])
    return m
def P2(a,r): a=math.radians(a); return Vector((CX+r*math.cos(a),CY+r*math.sin(a)))
idx=0
for C,room in BAYS:
    col=bpy.data.collections.get(room) or scn.collection
    for side,pier in ((-1,C-22.5),(1,C+22.5)):
        title,pid=WORKS[idx]; idx+=1
        im=bpy.data.images.load(ROOT+'textures/art/%s.png'%pid, check_existing=True); A=im.size[0]/im.size[1]
        # wall face plane: tangential ray from the bay toward the pier at r 16.3, mid height
        o=P2(C,16.3).to_3d(); o.z=-13.2; t=P2(pier,16.3).to_3d(); t.z=-13.2
        h,l,n,i,ob,mw=scn.ray_cast(dg,o,(t-o).normalized(),distance=12)
        if not h: continue
        if 'Pipe Partition' not in ob.name:
            # furniture stands between bay centre and the pier (Library bay bookcases):
            # probe the partition face perpendicularly, 8 deg into the bay from the pier
            sgn=1 if (C-pier)%360<180 else -1
            o=P2(pier+8*sgn,15.0).to_3d(); o.z=-13.2; t=P2(pier,15.0).to_3d(); t.z=-13.2
            h,l,n,i,ob,mw=scn.ray_cast(dg,o,(t-o).normalized(),distance=6)
            if not h: continue
        nrm=Vector((n.x,n.y)).normalized()
        if nrm.dot((o-l).to_2d())<0: nrm=-nrm            # face back into the room
        b_face=math.degrees(math.atan2(l.y-CY,l.x-CX))
        def wpt(r,z,out=0.0):
            q=P2(b_face,r)+nrm*out; return Vector((q.x,q.y,z))
        rs=[13.70+0.05*k for k in range(0,130)]; zs=[LD+0.05*k for k in range(0,62)]
        free=[]
        for r in rs:
            colfree=[]
            for z in zs:
                if z<Z_MIN or z>CEIL-M_TOP: colfree.append(False); continue
                s=wpt(r,z,0.85); hh,ll,nn,ii,oo,_=scn.ray_cast(dg,s,Vector((-nrm.x,-nrm.y,0)),distance=0.95)
                ok= hh and ('Pipe Partition' in oo.name) and (ll-wpt(r,z)).length<0.03
                colfree.append(bool(ok))
            free.append(colfree)
        # grow the duct margin: a cell needs M_DUCT of free wall below it
        md=int(round(M_DUCT/0.05)); me=int(round(M_END/0.05))
        ok=[[free[c][k] and all(free[c][max(0,k-j)] for j in range(1,md+1)) for k in range(len(zs))] for c in range(len(rs))]
        best=None
        for c0 in range(me,len(rs)):
            lo_,hi_=-1,len(zs)
            for c1 in range(c0,len(rs)-me):
                col_=ok[c1]
                # contiguous free run at mid-wall in this column
                ks=[k for k in range(len(zs)) if col_[k]]
                if not ks: break
                top=max(ks); bot=top
                while bot-1>=0 and col_[bot-1]: bot-=1
                lo_=max(lo_,bot); hi_=min(hi_,top)
                if hi_<=lo_: break
                Wm=(c1-c0+1)*0.05; Hm=(hi_-lo_+1)*0.05
                if Wm/Hm>A: Wa,Ha=Hm*A,Hm
                else: Wa,Ha=Wm,Wm/A
                if best is None or Wa*Ha>best[0]:
                    rc=rs[c0]+Wm/2-0.025
                    best=(Wa*Ha,rc,zs[lo_]+Hm/2-0.025,Wa,Ha,Wm,Hm)
        if best is None: continue
        _,rc,zc,W,H,Wm,Hm=best
        FR=0.055; LN=0.012
        W-=2*(FR+LN); H-=2*(FR+LN)                      # frame sits inside the found area
        yaw=math.atan2(nrm.y,nrm.x)
        m=L.Mesh('Art on Pipe Wall - %s'%title)
        c=wpt(rc,zc,0.030); m.box((0.050,W+2*(FR+LN),H+2*(FR+LN)),(c.x,c.y,c.z),frame_mat,yaw=yaw,bevel=0.010)
        c=wpt(rc,zc,0.058); m.box((0.010,W+2*LN,H+2*LN),(c.x,c.y,c.z),liner_mat,yaw=yaw,bevel=0.003)
        am=art_mat(title,pid)
        c=wpt(rc,zc,0.064); m.box((0.006,W,H),(c.x,c.y,c.z),am,yaw=yaw)
        ob=m.build(col,uv_scale=1.0,smooth_angle=30) or bpy.data.objects['Art on Pipe Wall - %s'%title]
        # canvas UVs: exactly one copy of the painting, the right way round for a viewer
        slot=[k for k,sl in enumerate(ob.material_slots) if sl.material==am][0]
        right=Vector((-nrm.y,nrm.x)); cc=wpt(rc,zc)
        uvl=ob.data.uv_layers.active; mw_=ob.matrix_world
        for poly in ob.data.polygons:
            if poly.material_index!=slot: continue
            for li in poly.loop_indices:
                pw=mw_@ob.data.vertices[ob.data.loops[li].vertex_index].co
                u=(Vector((pw.x-cc.x,pw.y-cc.y)).dot(right))/W+0.5; v=(pw.z-cc.z)/H+0.5
                uvl.data[li].uv=(min(1,max(0,u)),min(1,max(0,v)))
        R['art'].append({'work':title,'room':room,'pier':pier,'w_m':round(W,2),'h_m':round(H,2),
                         'clear_rect_m':[round(Wm,2),round(Hm,2)],'fill':round(W*H/(Wm*Hm),2),'r':round(rc,2),'z':round(zc,2)})
bpy.context.view_layer.update()
json.dump(R,open(ROOT+'recovery_review/pipe_art.json','w'),indent=1)
print('ART OK',len(R['art']))
for a in R['art']: print('ART',a['work'][:26].ljust(26),a['room'][:16].ljust(16),'%.2f x %.2f m'%(a['w_m'],a['h_m']),'of clear',a['clear_rect_m'])
