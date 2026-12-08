"""Convert the potted wedding garden into a walkable meadow garden.

One-shot Blender script, intended for the live-session bridge.
"""
import bpy
import bmesh
import json
import math
import random
from mathutils import Vector

ROOT = "/media/rhy/data/OpenAirShipsBlender"
Z = 18.0170498
C = Vector((0.923723, 0.925320, Z))
random.seed(9184)

assert not bpy.data.collections.get("09 - Meadow Garden and Water Feature"), "Meadow garden already exists"

# Preserve an exact recoverable checkpoint before touching any garden mesh.
bpy.ops.wm.save_as_mainfile(filepath=ROOT + "/AirShip - Before Meadow Garden.blend")

garden = bpy.data.collections.get("07 - Edible Wedding Garden")
assert garden, "Edible garden collection is missing"
col = bpy.data.collections.new("09 - Meadow Garden and Water Feature")
bpy.context.scene.collection.children.link(col)


def material(name, color, roughness=0.5, metallic=0.0):
    old = bpy.data.materials.get(name)
    if old:
        return old
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*color, 1.0)
    m.use_nodes = True
    p = m.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value = (*color, 1.0)
    p.inputs["Roughness"].default_value = roughness
    p.inputs["Metallic"].default_value = metallic
    return m


grass_mat = material("Meadow - Layered fine lawn", (0.075, 0.235, 0.028), 0.9)
gn = grass_mat.node_tree.nodes
gl = grass_mat.node_tree.links
gp = gn.get("Principled BSDF")
noise = gn.new("ShaderNodeTexNoise")
noise.inputs["Scale"].default_value = 5.5
noise.inputs["Detail"].default_value = 5.0
noise.inputs["Roughness"].default_value = 0.7
ramp = gn.new("ShaderNodeValToRGB")
ramp.color_ramp.elements[0].color = (0.018, 0.085, 0.007, 1)
ramp.color_ramp.elements[1].color = (0.19, 0.39, 0.045, 1)
gl.new(noise.outputs["Fac"], ramp.inputs[0])
gl.new(ramp.outputs["Color"], gp.inputs["Base Color"])
bump = gn.new("ShaderNodeBump")
bump.inputs["Strength"].default_value = 0.28
bump.inputs["Distance"].default_value = 0.035
gl.new(noise.outputs["Fac"], bump.inputs["Height"])
gl.new(bump.outputs["Normal"], gp.inputs["Normal"])

blade_mat = material("Meadow - Fresh grass blades", (0.055, 0.285, 0.018), 0.82)
bark_mat = bpy.data.materials.get("Garden - Warm bark") or material("Garden - Warm bark", (.19, .095, .035), .85)
vine_mat = material("Meadow - Mature grapevine trunk", (.145, .062, .018), .9)
stone_mat = material("Water feature - Warm river stone", (.30, .255, .19), .78)
dark_stone_mat = material("Water feature - Submerged stone", (.045, .055, .04), .92)
lily_mat = material("Water feature - Lily pads", (.055, .24, .045), .63)
flower_mat = material("Water feature - Water lily petals", (.94, .73, .75), .48)
flower_center_mat = material("Water feature - Lily gold", (.95, .48, .04), .42)
water_mat = material("Water feature - Clear recirculating water", (.025, .23, .31), .08)
wp = water_mat.node_tree.nodes.get("Principled BSDF")
if "Transmission Weight" in wp.inputs:
    wp.inputs["Transmission Weight"].default_value = 0.72
elif "Transmission" in wp.inputs:
    wp.inputs["Transmission"].default_value = 0.72
wp.inputs["Metallic"].default_value = 0.0
if "IOR" in wp.inputs:
    wp.inputs["IOR"].default_value = 1.333
wp.inputs["Alpha"].default_value = 0.78
water_mat.diffuse_color = (.025, .23, .31, .78)
try:
    water_mat.surface_render_method = 'DITHERED'
except Exception:
    try:
        water_mat.blend_method = 'BLEND'
    except Exception:
        pass


class Geo:
    def __init__(self):
        self.v, self.f, self.mi = [], [], []

    def face(self, verts, mi=0):
        self.f.append(verts)
        self.mi.append(mi)

    def tube(self, a, b, r1, r2, mi=0, sides=10):
        a, b = Vector(a), Vector(b)
        direction = b - a
        if direction.length < 1e-7:
            return
        q = direction.to_track_quat('Z', 'Y')
        start = len(self.v)
        for p, radius in ((a, r1), (b, r2)):
            for j in range(sides):
                ang = 2 * math.pi * j / sides
                self.v.append(p + q @ Vector((radius * math.cos(ang), radius * math.sin(ang), 0)))
        for j in range(sides):
            self.face([start+j, start+(j+1)%sides, start+sides+(j+1)%sides, start+sides+j], mi)
        self.face([start+j for j in reversed(range(sides))], mi)
        self.face([start+sides+j for j in range(sides)], mi)

    def ellipsoid(self, p, scale, mi=0, rings=6, sides=10):
        p, scale = Vector(p), Vector(scale)
        start = len(self.v)
        for row in range(rings + 1):
            t = math.pi * row / rings
            for j in range(sides):
                a = 2 * math.pi * j / sides
                self.v.append(p + Vector((scale.x*math.sin(t)*math.cos(a), scale.y*math.sin(t)*math.sin(a), scale.z*math.cos(t))))
        for row in range(rings):
            for j in range(sides):
                self.face([start+row*sides+j, start+row*sides+(j+1)%sides,
                           start+(row+1)*sides+(j+1)%sides, start+(row+1)*sides+j], mi)

    def object(self, name, materials):
        me = bpy.data.meshes.new(name)
        me.from_pydata(self.v, [], self.f)
        me.update()
        ob = bpy.data.objects.new(name, me)
        col.objects.link(ob)
        for m in materials:
            me.materials.append(m)
        for poly, mi in zip(me.polygons, self.mi):
            poly.material_index = mi
            poly.use_smooth = len(poly.vertices) >= 4
        return ob


def remove_material_faces(ob, indices):
    if ob.type != 'MESH':
        return 0
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    doomed = [f for f in bm.faces if f.material_index in indices]
    count = len(doomed)
    if doomed:
        bmesh.ops.delete(bm, geom=doomed, context='FACES')
    bm.to_mesh(ob.data)
    bm.free()
    ob.data.update()
    return count


# Remove every visible planter shell, soil cap, and decorative planter band.
removed_faces = 0
removed_objects = []
for ob in list(garden.objects):
    if ob.name.startswith("Grape planter"):
        removed_objects.append(ob.name)
        bpy.data.objects.remove(ob, do_unlink=True)
    elif ob.name.startswith("Orchard ") or ob.name.startswith("Date palm "):
        removed_faces += remove_material_faces(ob, {0, 1, 15})
    elif ob.name.startswith("Edible wedding border - Strawberries"):
        removed_faces += remove_material_faces(ob, {0, 1, 15})
        # Their crowns formerly sat at the top of a raised pot.
        for v in ob.data.vertices:
            v.co.z -= 0.31
        ob.data.update()
    elif ob.name.startswith("Botanical plaque -"):
        # Preserve labels in the file while keeping the natural garden uncluttered.
        ob.hide_viewport = True
        ob.hide_render = True


def polar(angle_deg, radius):
    a = math.radians(angle_deg)
    return Vector((C.x + radius*math.cos(a), C.y + radius*math.sin(a)))


# A gently meandering, continuous promenade around the middle of the annular deck.
route = [
    polar(-62, 9.20), polar(-84, 10.25), polar(-116, 10.95),
    polar(-151, 10.20), polar(-179, 11.05), polar(151, 10.75),
    polar(121, 11.05), polar(93, 10.65), polar(63, 11.50),
    polar(34, 10.95), polar(4, 11.35), polar(-27, 11.05),
    polar(-49, 9.90), polar(-62, 9.20)
]


def point_segment_distance(p, a, b):
    ab = b - a
    if ab.length_squared < 1e-9:
        return (p-a).length
    t = max(0.0, min(1.0, (p-a).dot(ab) / ab.length_squared))
    return (p - (a + ab*t)).length


def route_distance(p):
    return min(point_segment_distance(p, route[i], route[i+1]) for i in range(len(route)-1))


patio = Vector((-8.05, -3.00))
pond_center = Vector((C.x + 10.50, C.y + 4.40))
pond_angle = math.atan2(4.40, 10.50) + math.pi/2
ca, sa = math.cos(pond_angle), math.sin(pond_angle)


def pond_local(p):
    d = p - pond_center
    return Vector((d.x*ca + d.y*sa, -d.x*sa + d.y*ca))


def is_open(p, r, angle_deg):
    # 1.65 m wide primary path, generous patio, grape aisle, stair landing, and pond.
    if route_distance(p) < 0.82:
        return True
    if (p - patio).length < 2.18:
        return True
    rel = p - Vector((C.x, C.y))
    if abs(rel.x) < 4.25 and 9.75 < rel.y < 13.75:
        return True
    if -81.5 < angle_deg < -46.0 and r < 9.85:
        return True
    q = pond_local(p)
    if (q.x/2.05)**2 + (q.y/1.23)**2 < 1.0:
        return True
    return False


# Polar landscape mesh: only cells outside the circulation route are skinned.
na, nr = 192, 34
r0, r1 = 8.46, 14.82
verts = []
for ia in range(na + 1):
    a = 2*math.pi*ia/na
    adeg = math.degrees(math.atan2(math.sin(a), math.cos(a)))
    for ir in range(nr + 1):
        r = r0 + (r1-r0)*ir/nr
        p2 = Vector((C.x+r*math.cos(a), C.y+r*math.sin(a)))
        dpath = route_distance(p2)
        edge_fade = min((r-r0)/.65, (r1-r)/.65, 1.0)
        path_fade = max(0.0, min(1.0, (dpath-.78)/1.32))
        # Several overlapping low hills read as small grassy knolls, not a flat mat.
        wave = .028*math.sin(a*5.0 + r*.72) + .018*math.sin(a*9.0-r*1.15)
        height = .025 + max(0.0, (.17 + wave) * min(edge_fade, path_fade))
        verts.append((p2.x, p2.y, Z+height))
faces = []
for ia in range(na):
    a = 2*math.pi*(ia+.5)/na
    adeg = math.degrees(math.atan2(math.sin(a), math.cos(a)))
    for ir in range(nr):
        r = r0 + (r1-r0)*(ir+.5)/nr
        p2 = Vector((C.x+r*math.cos(a), C.y+r*math.sin(a)))
        if not is_open(p2, r, adeg):
            i = ia*(nr+1)+ir
            faces.append((i, i+nr+1, i+nr+2, i+1))
me = bpy.data.meshes.new("Meandering meadow knolls mesh")
me.from_pydata(verts, [], faces)
me.materials.append(grass_mat)
me.update()
knolls = bpy.data.objects.new("Meandering meadow knolls - tile path reveal", me)
col.objects.link(knolls)
solid = knolls.modifiers.new("Soft planted edge depth", 'SOLIDIFY')
solid.thickness = 0.045
solid.offset = -1.0
bev = knolls.modifiers.new("Soft knoll edge", 'BEVEL')
bev.width = 0.025
bev.segments = 2


# Natural trunk/root collars replace the concealed sections that were inside pots.
roots = Geo()
manifest = json.load(open(ROOT + "/recovery_review/wedding_garden_manifest.json"))
tree_positions = [Vector(t["position"]) for t in manifest["trees"] if t["kind"] != "Date palm"]
palm_positions = [Vector(t["position"]) for t in manifest["trees"] if t["kind"] == "Date palm"]
for p in tree_positions:
    roots.tube((p.x,p.y,Z+.03),(p.x,p.y,Z+.68),.115,.071,0,12)
    for k in range(5):
        a = 2*math.pi*k/5 + .35
        roots.tube((p.x,p.y,Z+.09),(p.x+.31*math.cos(a),p.y+.31*math.sin(a),Z+.035),.055,.018,0,7)
for p in palm_positions:
    roots.tube((p.x,p.y,Z+.03),(p.x+.08,p.y,Z+.76),.165,.115,0,14)
    for k in range(7):
        a = 2*math.pi*k/7
        roots.tube((p.x,p.y,Z+.09),(p.x+.38*math.cos(a),p.y+.38*math.sin(a),Z+.035),.06,.018,0,7)
roots.object("Natural root flares - orchard and palms", [bark_mat])

# Mature lower grape stems rise directly out of the planting beds.
stems = Geo()
arbor_origin = C + Vector((0, 11.75, 0))
for x in (-3.5, 0, 3.5):
    for y in (-1.6, 1.6):
        p = arbor_origin + Vector((x, y, 0))
        stems.tube((p.x,p.y,Z+.025),(p.x,p.y,Z+.45),.055,.026,0,9)
        for k in range(3):
            a = 2*math.pi*k/3
            stems.tube((p.x,p.y,Z+.06),(p.x+.18*math.cos(a),p.y+.18*math.sin(a),Z+.028),.028,.008,0,6)
stems.object("Grape vines - Grounded lower stems", [vine_mat])


# Fine crossed blades emphasize the grass at eye level without obscuring the tile.
blade_v, blade_f = [], []
for _ in range(2600):
    a = random.uniform(-math.pi, math.pi)
    r = math.sqrt(random.uniform(r0*r0, r1*r1))
    p2 = Vector((C.x+r*math.cos(a), C.y+r*math.sin(a)))
    adeg = math.degrees(a)
    if is_open(p2, r, adeg):
        continue
    dpath = route_distance(p2)
    hbase = Z + .055 + .10*max(0, min(1, (dpath-.8)/1.4))
    h = random.uniform(.055, .14)
    w = random.uniform(.012, .026)
    theta = random.uniform(0, math.pi)
    side = Vector((math.cos(theta)*w, math.sin(theta)*w))
    lean = Vector((random.uniform(-.035,.035), random.uniform(-.035,.035)))
    i = len(blade_v)
    blade_v.extend([(p2.x-side.x,p2.y-side.y,hbase),(p2.x+side.x,p2.y+side.y,hbase),
                    (p2.x+lean.x,p2.y+lean.y,hbase+h)])
    blade_f.append((i,i+1,i+2))
bme = bpy.data.meshes.new("Meadow grass blade mesh")
bme.from_pydata(blade_v, [], blade_f)
bme.materials.append(blade_mat)
bme.update()
bob = bpy.data.objects.new("Meadow - Fine grass blade clusters", bme)
col.objects.link(bob)


def ellipse_disc(name, center, ax, ay, z, mat, segments=64):
    vs = [(center.x, center.y, z)]
    for j in range(segments):
        t = 2*math.pi*j/segments
        lx, ly = ax*math.cos(t), ay*math.sin(t)
        x = center.x + lx*ca - ly*sa
        y = center.y + lx*sa + ly*ca
        vs.append((x,y,z))
    fs = [(0,j+1,(j+1)%segments+1) for j in range(segments)]
    mesh = bpy.data.meshes.new(name+" mesh")
    mesh.from_pydata(vs,[],fs)
    mesh.materials.append(mat)
    mesh.update()
    ob = bpy.data.objects.new(name,mesh)
    col.objects.link(ob)
    return ob


# An off-path natural pond with a small recirculating stone cascade.
ellipse_disc("Water feature - Dark natural pond bed", pond_center, 1.72, .88, Z+.032, dark_stone_mat)
water = ellipse_disc("Water feature - Clear lily pond", pond_center, 1.55, .72, Z+.082, water_mat, 96)
water["recirculating_feature"] = True
water["no_open_water_over_hull_opening"] = True

rocks = Geo()
for j in range(34):
    t = 2*math.pi*j/34
    ax = 1.73 + random.uniform(-.08,.08)
    ay = .92 + random.uniform(-.055,.055)
    lx, ly = ax*math.cos(t), ay*math.sin(t)
    p = Vector((pond_center.x + lx*ca-ly*sa, pond_center.y+lx*sa+ly*ca, Z+.105))
    rocks.ellipsoid(p,(random.uniform(.17,.27),random.uniform(.14,.22),random.uniform(.09,.16)),0,5,9)
# Cascade mound at the long-axis garden end.
end_dir = Vector((ca, sa))
cross = Vector((-sa, ca))
cascade_positions = [
    pond_center + end_dir*1.40 + cross*(-.18),
    pond_center + end_dir*1.53 + cross*(.14),
    pond_center + end_dir*1.70,
    pond_center + end_dir*1.78 + cross*(-.22),
]
for k,p in enumerate(cascade_positions):
    rocks.ellipsoid((p.x,p.y,Z+.18+.10*k),( .36-.025*k, .28-.02*k, .20),0,6,10)
rocks.object("Water feature - River stone pond rim and cascade", [stone_mat])

# Two translucent water ribbons make the cascade legible from the promenade.
for k in range(2):
    start = pond_center + end_dir*(1.76-.14*k) + cross*(.03*k)
    vs = []
    for s in range(7):
        t=s/6
        p=start-end_dir*(.68*t)
        width=.18*(1-.35*t)
        z=Z+.60*(1-t)+.095*t
        vs.extend([(p.x+cross.x*width,p.y+cross.y*width,z),(p.x-cross.x*width,p.y-cross.y*width,z)])
    fs=[(2*s,2*s+1,2*s+3,2*s+2) for s in range(6)]
    mew=bpy.data.meshes.new("Cascade water ribbon mesh")
    mew.from_pydata(vs,[],fs);mew.materials.append(water_mat);mew.update()
    obw=bpy.data.objects.new("Water feature - Gentle cascade %02d"%(k+1),mew);col.objects.link(obw)

# Lily pads and compact blossoms.
lilies = Geo()
for j in range(12):
    while True:
        lx=random.uniform(-1.15,1.15);ly=random.uniform(-.48,.48)
        if (lx/1.25)**2+(ly/.55)**2 < 1: break
    p=Vector((pond_center.x+lx*ca-ly*sa,pond_center.y+lx*sa+ly*ca,Z+.092))
    rad=random.uniform(.10,.18);start=len(lilies.v)
    lilies.v.append(p)
    n=14
    for q in range(n):
        t=2*math.pi*q/n
        rr=rad*(.25 if q in (0,1) else 1)
        lilies.v.append(p+Vector((rr*math.cos(t),rr*math.sin(t),.006*math.sin(t*2))))
    for q in range(n):lilies.face([start,start+q+1,start+(q+1)%n+1],0)
    if j in (1,4,8,10):
        for q in range(9):
            t=2*math.pi*q/9
            petal=p+Vector((.055*math.cos(t),.055*math.sin(t),.035))
            lilies.ellipsoid(petal,(.045,.018,.009),1,4,7)
        lilies.ellipsoid(p+Vector((0,0,.045)),(.025,.025,.015),2,4,7)
lilies.object("Water feature - Lily pads and blossoms",[lily_mat,flower_mat,flower_center_mat])


report = {
    "removed_planter_faces": removed_faces,
    "removed_grape_planter_objects": removed_objects,
    "tile_path_width_m": 1.64,
    "path_style": "continuous meandering promenade connecting stairs, patio, orchard and grape arbor",
    "grass_cells": len(faces),
    "grass_blades": len(blade_f),
    "water_feature": "recirculating naturalistic lily pond and gentle stone cascade",
    "pond_center": list(pond_center),
    "checkpoint": ROOT + "/AirShip - Before Meadow Garden.blend",
    "output": ROOT + "/AirShip - Meadow Wedding Garden.blend"
}
with open(ROOT+"/recovery_review/meadow_garden_report.json","w") as f:
    json.dump(report,f,indent=2)

bpy.context.scene["meadow_garden_v1"] = True
bpy.ops.wm.save_as_mainfile(filepath=ROOT + "/AirShip - Meadow Wedding Garden.blend")

# Present the full deck immediately in the Blender window the user already has open.
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type == 'VIEW_3D':
            rv = area.spaces.active.region_3d
            rv.view_location = C + Vector((0,0,.7))
            rv.view_rotation = Vector((-.72,-1.0,1.32)).to_track_quat('Z','Y')
            rv.view_distance = 33.0
            rv.view_perspective = 'PERSP'
            area.spaces.active.shading.type = 'MATERIAL'
            area.tag_redraw()

print("MEADOW_GARDEN_COMPLETE", json.dumps(report))
