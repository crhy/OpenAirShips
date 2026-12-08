"""Shared helpers for building the OpenAirShips interiors inside the live Blender session.

Conventions (all world metres, Blender Z-up):
  * Polar placement is around the craft axis C; angle 0 deg = +X, 90 deg = +Y.
  * Custom meshes get world-scale box-projected UVs (1 UV unit = 1 m) so PBR
    textures tile at real size and export cleanly to Unreal Engine.
  * Poly Haven models are appended once into an excluded template collection and
    placed as linked-data copies (shared meshes -> instanced static meshes in UE).
  * Every builder replaces an existing object of the same name, so zone scripts
    can be re-run while iterating.
"""
import bmesh
import bpy
import math
import os
from mathutils import Matrix, Vector

ROOT = '/media/rhy/data/OpenAirShipsBlender'
PH = ROOT + '/assets/polyhaven'
C = Vector((0.923723, 0.925320, 0.0))

# Main floor envelope (ray-cast probe, recovery_review/main_floor/geometry_probe.json)
FLOOR = -12.229            # structural floor surface
FIN = FLOOR + 0.02         # finished floor surface (tile/parquet slabs are 20 mm)
CEIL = -9.17               # structural ceiling
CORE_R = 8.09              # central core wall radius
DUCT_ANGLES = [0, 45, 90, 135, 180, 225, 270, 315]
INTERIOR_ROOT = '10 - Main Floor Interior'
LIBRARY_ROOT = '_Asset Templates (excluded)'


def glass_radius(z):
    """Radius of the leaning window glass at height z (29.82 m at z=-12.0, 31.83 m at z=-9.6)."""
    return 29.82 + (z + 12.0) * (31.83 - 29.82) / 2.4


# ----------------------------------------------------------------------------- placement

def P(angle_deg, r, z=None):
    a = math.radians(angle_deg)
    return Vector((C.x + r * math.cos(a), C.y + r * math.sin(a), FIN if z is None else z))


def yaw_facing(pos, target):
    """Yaw so a model's front (-Y, the Poly Haven convention) faces target."""
    d = Vector(target) - Vector(pos)
    return math.atan2(d.x, -d.y)


def yaw_center(angle_deg):
    """Yaw so the front faces the craft axis from the given polar angle."""
    return math.radians(angle_deg) + math.pi / 2


def yaw_out(angle_deg):
    """Yaw so the front faces the windows from the given polar angle."""
    return math.radians(angle_deg) - math.pi / 2


# ----------------------------------------------------------------------------- collections

def collection(*path):
    parent = bpy.context.scene.collection
    for name in path:
        col = bpy.data.collections.get(name)
        if col is None:
            col = bpy.data.collections.new(name)
        if col.name not in parent.children:
            parent.children.link(col)
        parent = col
    return parent


def zone(*path):
    return collection(INTERIOR_ROOT, *path)


def clear_collection(col):
    for ob in list(col.all_objects):
        data = ob.data
        bpy.data.objects.remove(ob, do_unlink=True)
        if data is not None and getattr(data, 'users', 1) == 0:
            if isinstance(data, bpy.types.Mesh):
                bpy.data.meshes.remove(data)
            elif isinstance(data, bpy.types.Light):
                bpy.data.lights.remove(data)
            elif isinstance(data, bpy.types.Camera):
                bpy.data.cameras.remove(data)


def remove_object(name):
    ob = bpy.data.objects.get(name)
    if ob is None:
        return
    data = ob.data
    bpy.data.objects.remove(ob, do_unlink=True)
    if isinstance(data, bpy.types.Mesh) and data.users == 0:
        bpy.data.meshes.remove(data)
    elif isinstance(data, bpy.types.Light) and data.users == 0:
        bpy.data.lights.remove(data)


# ----------------------------------------------------------------------------- materials

def _image(path, non_color=False):
    img = bpy.data.images.load(path, check_existing=True)
    if non_color:
        img.colorspace_settings.name = 'Non-Color'
    return img


def _tex_files(tex_id):
    folder = os.path.join(PH, 'textures', tex_id)
    files = {}
    for fn in os.listdir(folder):
        for key in ('diff', 'albedo', 'rough', 'nor_gl', 'metal', 'ao'):
            if f'_{key}_' in fn:
                files['diff' if key == 'albedo' else key] = os.path.join(folder, fn)
    return files


def _fresh_material(name, rebuild):
    mat = bpy.data.materials.get(name)
    if mat is not None and not rebuild and mat.use_nodes and len(mat.node_tree.nodes) > 1:
        return mat, False
    if mat is None:
        mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.node_tree.nodes.clear()
    return mat, True


def tex_mat(name, tex_id, scale=1.0, tint=None, desaturate=False, value=1.0, saturation=None, rough_mult=1.0,
            rough_add=0.0, duotone=None, duotone_range=(0.2, 0.6),
            metallic=None, normal_strength=1.0, coat=0.0, sheen=0.0, sheen_tint=(1, 1, 1, 1), rotate_deg=0.0,
            rebuild=False):
    """UV-mapped Poly Haven PBR material. scale = metres covered by one texture tile."""
    mat, new = _fresh_material(name, rebuild)
    if not new:
        return mat
    files = _tex_files(tex_id)
    nt = mat.node_tree
    n, l = nt.nodes, nt.links
    out = n.new('ShaderNodeOutputMaterial'); out.location = (900, 0)
    bsdf = n.new('ShaderNodeBsdfPrincipled'); bsdf.location = (600, 0)
    coord = n.new('ShaderNodeTexCoord'); coord.location = (-900, 0)
    mapping = n.new('ShaderNodeMapping'); mapping.location = (-700, 0)
    mapping.inputs['Scale'].default_value = (1 / scale, 1 / scale, 1 / scale)
    mapping.inputs['Rotation'].default_value = (0, 0, math.radians(rotate_deg))
    l.new(coord.outputs['UV'], mapping.inputs['Vector'])

    diff = n.new('ShaderNodeTexImage'); diff.location = (-450, 250)
    diff.image = _image(files['diff'])
    l.new(mapping.outputs['Vector'], diff.inputs['Vector'])
    color = diff.outputs['Color']
    if desaturate or value != 1.0 or saturation is not None:
        hsv = n.new('ShaderNodeHueSaturation'); hsv.location = (-150, 250)
        hsv.inputs['Saturation'].default_value = 0.0 if desaturate else (1.0 if saturation is None else saturation)
        hsv.inputs['Value'].default_value = value
        l.new(color, hsv.inputs['Color'])
        color = hsv.outputs['Color']
    if duotone is not None:
        bw = n.new('ShaderNodeRGBToBW'); bw.location = (-150, 450)
        mr = n.new('ShaderNodeMapRange'); mr.location = (0, 450); mr.clamp = True
        mr.inputs['From Min'].default_value, mr.inputs['From Max'].default_value = duotone_range
        duo = n.new('ShaderNodeMixRGB'); duo.location = (200, 450)
        duo.inputs['Color1'].default_value = duotone[0]
        duo.inputs['Color2'].default_value = duotone[1]
        l.new(color, bw.inputs['Color']); l.new(bw.outputs['Val'], mr.inputs['Value'])
        l.new(mr.outputs['Result'], duo.inputs['Fac'])
        color = duo.outputs['Color']
    if tint is not None:
        mix = n.new('ShaderNodeMixRGB'); mix.location = (100, 250)
        mix.blend_type = 'MULTIPLY'
        mix.inputs['Fac'].default_value = 1.0
        mix.inputs['Color2'].default_value = tint
        l.new(color, mix.inputs['Color1'])
        color = mix.outputs['Color']
    l.new(color, bsdf.inputs['Base Color'])

    if 'rough' in files:
        rough = n.new('ShaderNodeTexImage'); rough.location = (-450, -50)
        rough.image = _image(files['rough'], True)
        l.new(mapping.outputs['Vector'], rough.inputs['Vector'])
        m = n.new('ShaderNodeMath'); m.location = (-150, -50); m.operation = 'MULTIPLY'
        m.inputs[1].default_value = rough_mult
        a = n.new('ShaderNodeMath'); a.location = (50, -50); a.operation = 'ADD'; a.use_clamp = True
        a.inputs[1].default_value = rough_add
        l.new(rough.outputs['Color'], m.inputs[0]); l.new(m.outputs['Value'], a.inputs[0])
        l.new(a.outputs['Value'], bsdf.inputs['Roughness'])
    if 'nor_gl' in files:
        nor = n.new('ShaderNodeTexImage'); nor.location = (-450, -350)
        nor.image = _image(files['nor_gl'], True)
        l.new(mapping.outputs['Vector'], nor.inputs['Vector'])
        nm = n.new('ShaderNodeNormalMap'); nm.location = (200, -350)
        nm.inputs['Strength'].default_value = normal_strength
        l.new(nor.outputs['Color'], nm.inputs['Color']); l.new(nm.outputs['Normal'], bsdf.inputs['Normal'])
    if metallic is not None:
        bsdf.inputs['Metallic'].default_value = metallic
    elif 'metal' in files:
        met = n.new('ShaderNodeTexImage'); met.location = (-450, -650)
        met.image = _image(files['metal'], True)
        l.new(mapping.outputs['Vector'], met.inputs['Vector'])
        l.new(met.outputs['Color'], bsdf.inputs['Metallic'])
    bsdf.inputs['Coat Weight'].default_value = coat
    bsdf.inputs['Sheen Weight'].default_value = sheen
    bsdf.inputs['Sheen Tint'].default_value = sheen_tint
    l.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
    mat.diffuse_color = tint if tint is not None else (0.7, 0.7, 0.7, 1)
    return mat


def solid_mat(name, color, roughness=0.5, metallic=0.0, coat=0.0, coat_roughness=0.05, emission=None, strength=0.0,
              transmission=0.0, ior=1.45, alpha=1.0, sheen=0.0, rebuild=False):
    mat, new = _fresh_material(name, rebuild)
    if not new:
        return mat
    n, l = mat.node_tree.nodes, mat.node_tree.links
    out = n.new('ShaderNodeOutputMaterial'); out.location = (400, 0)
    b = n.new('ShaderNodeBsdfPrincipled')
    b.inputs['Base Color'].default_value = color
    b.inputs['Roughness'].default_value = roughness
    b.inputs['Metallic'].default_value = metallic
    b.inputs['Coat Weight'].default_value = coat
    b.inputs['Coat Roughness'].default_value = coat_roughness
    b.inputs['Transmission Weight'].default_value = transmission
    b.inputs['IOR'].default_value = ior
    b.inputs['Alpha'].default_value = alpha
    b.inputs['Sheen Weight'].default_value = sheen
    if emission is not None:
        b.inputs['Emission Color'].default_value = emission
        b.inputs['Emission Strength'].default_value = strength
    l.new(b.outputs['BSDF'], out.inputs['Surface'])
    mat.diffuse_color = color
    mat.metallic = metallic
    mat.roughness = roughness
    return mat


def palette(rebuild=False):
    """The Imperial Sky Palace material palette (created once, reused by every zone)."""
    M = {}
    M['marble'] = tex_mat('IS - Calacatta Marble (polished)', 'marble_01', scale=4.2, saturation=0.45, value=1.12,
                          rough_mult=0.3, coat=0.3, rebuild=rebuild)
    M['nero'] = tex_mat('IS - Nero Marquina Marble', 'marble_01', scale=1.6, desaturate=True, value=0.16,
                        tint=(0.55, 0.55, 0.6, 1), rough_mult=0.3, coat=0.5, rebuild=rebuild)
    M['verde'] = tex_mat('IS - Verde Guatemala Marble', 'marble_01', scale=1.4, desaturate=True, value=0.35,
                         tint=(0.12, 0.42, 0.26, 1), rough_mult=0.3, coat=0.5, rebuild=rebuild)
    M['rosso'] = tex_mat('IS - Rosso Levanto Marble', 'marble_01', scale=1.4, desaturate=True, value=0.45,
                         tint=(0.55, 0.12, 0.10, 1), rough_mult=0.3, coat=0.5, rebuild=rebuild)
    M['gold'] = solid_mat('IS - Polished Gold Leaf', (1.0, 0.72, 0.30, 1), roughness=0.16, metallic=1.0, rebuild=rebuild)
    M['brass'] = solid_mat('IS - Brushed Champagne Brass', (0.86, 0.68, 0.42, 1), roughness=0.32, metallic=1.0, rebuild=rebuild)
    M['bronze'] = solid_mat('IS - Champagne Bronze Window Frame', (0.52, 0.40, 0.27, 1), roughness=0.3, metallic=1.0, rebuild=rebuild)
    M['chrome'] = solid_mat('IS - Mirror Chrome', (0.9, 0.9, 0.92, 1), roughness=0.06, metallic=1.0, rebuild=rebuild)
    M['parquet_dark'] = tex_mat('IS - Herringbone Parquet (espresso)', 'herringbone_parquet', scale=3.0,
                                tint=(0.36, 0.25, 0.19, 1), rough_mult=0.8, rough_add=0.2, coat=0.1, rebuild=rebuild)
    M['parquet_honey'] = tex_mat('IS - Herringbone Parquet (honey oak)', 'herringbone_parquet', scale=3.0,
                                 rough_mult=0.8, rough_add=0.2, coat=0.1, rebuild=rebuild)
    M['parquet_versailles'] = tex_mat('IS - Diagonal Parquet (Versailles walnut)', 'diagonal_parquet', scale=3.4,
                                      saturation=0.3, tint=(0.60, 0.46, 0.33, 1), rough_mult=0.8, rough_add=0.22, coat=0.1, rebuild=rebuild)
    M['walnut'] = tex_mat('IS - Black Walnut (lacquered)', 'black_walnut_veneer_01', scale=1.2, desaturate=True, value=0.42,
                          tint=(0.50, 0.32, 0.20, 1), rough_mult=0.45, coat=0.5, rebuild=rebuild)
    M['ebony'] = tex_mat('IS - Macassar Ebony (piano gloss)', 'smoked_walnut_veneer', scale=1.0, desaturate=True, value=0.2,
                         tint=(0.55, 0.42, 0.34, 1), rough_mult=0.25, coat=1.0, rebuild=rebuild)
    M['rosewood'] = tex_mat('IS - Rosewood Burl', 'rosewood_veneer1', scale=1.0, rough_mult=0.35, coat=0.8, rebuild=rebuild)
    M['velvet_emerald'] = tex_mat('IS - Velvet (emerald)', 'velour_velvet', scale=0.6, desaturate=True, value=1.0,
                                  tint=(0.02, 0.24, 0.12, 1), metallic=0.0, rough_mult=1.1, sheen=0.35, rebuild=rebuild)
    M['velvet_oxblood'] = tex_mat('IS - Velvet (oxblood)', 'velour_velvet', scale=0.6, desaturate=True, value=1.0,
                                  tint=(0.3, 0.025, 0.04, 1), metallic=0.0, rough_mult=1.1, sheen=0.35, rebuild=rebuild)
    M['velvet_sapphire'] = tex_mat('IS - Velvet (midnight sapphire)', 'velour_velvet', scale=0.6, desaturate=True, value=1.0,
                                  tint=(0.025, 0.05, 0.24, 1), metallic=0.0, rough_mult=1.1, sheen=0.35, rebuild=rebuild)
    M['velvet_blush'] = tex_mat('IS - Velvet (blush champagne)', 'velour_velvet', scale=0.6, desaturate=True, value=1.0,
                                  tint=(0.72, 0.42, 0.36, 1), metallic=0.0, rough_mult=1.1, sheen=0.35, rebuild=rebuild)
    M['velvet_ivory'] = tex_mat('IS - Velvet (ivory)', 'velour_velvet', scale=0.6, desaturate=True, value=1.0,
                                  tint=(0.8, 0.72, 0.6, 1), metallic=0.0, rough_mult=1.1, sheen=0.35, rebuild=rebuild)
    M['boucle'] = tex_mat('IS - Boucle Wool (cream)', 'wool_boucle', scale=0.5, desaturate=True, value=1.1,
                          tint=(0.90, 0.84, 0.72, 1), metallic=0.0, sheen=0.3, rebuild=rebuild)
    M['silk'] = tex_mat('IS - Silk Damask Wall Panel (champagne)', 'floral_jacquard', scale=0.9, metallic=0.0,
                        duotone=((0.46, 0.34, 0.20, 1), (0.86, 0.76, 0.58, 1)), duotone_range=(0.12, 0.42),
                        rough_mult=0.7, sheen=0.3, rebuild=rebuild)
    M['silk_sheet'] = tex_mat('IS - Silk Satin Bedding (pearl)', 'crepe_satin', scale=0.7, desaturate=True, value=1.05,
                              tint=(0.93, 0.89, 0.84, 1), metallic=0.0, rough_mult=0.6, sheen=0.3, rebuild=rebuild)
    M['damask_gold'] = tex_mat('IS - Gold Damask Jacquard', 'floral_jacquard', scale=0.45, metallic=0.25,
                               duotone=((0.30, 0.18, 0.05, 1), (0.95, 0.70, 0.30, 1)), duotone_range=(0.12, 0.42),
                               rough_mult=0.6, sheen=0.3, rebuild=rebuild)
    M['rug_imperial'] = tex_mat('IS - Imperial Damask Rug (burgundy & gold)', 'floral_jacquard', scale=0.95, metallic=0.0,
                                duotone=((0.11, 0.01, 0.018, 1), (0.62, 0.40, 0.14, 1)), duotone_range=(0.16, 0.34),
                                rough_mult=1.3, sheen=0.12, rebuild=rebuild)
    M['rug_sapphire'] = tex_mat('IS - Damask Rug (sapphire & silver)', 'floral_jacquard', scale=1.5, metallic=0.0,
                                duotone=((0.015, 0.025, 0.10, 1), (0.42, 0.48, 0.62, 1)), duotone_range=(0.12, 0.42),
                                rough_mult=1.3, sheen=0.12, rebuild=rebuild)
    M['rug_cream'] = tex_mat('IS - Damask Rug (ivory & champagne)', 'floral_jacquard', scale=1.0, metallic=0.0,
                             duotone=((0.55, 0.48, 0.38, 1), (0.88, 0.84, 0.76, 1)), duotone_range=(0.16, 0.34),
                             rough_mult=1.3, sheen=0.12, rebuild=rebuild)
    M['leather_cognac'] = tex_mat('IS - Leather (cognac)', 'brown_leather', scale=0.8, rough_mult=0.8, coat=0.2, rebuild=rebuild)
    M['leather_ivory'] = tex_mat('IS - Leather (ivory)', 'leather_white', scale=0.8, rough_mult=0.8, rebuild=rebuild)
    M['plaster'] = tex_mat('IS - Venetian Plaster (ivory)', 'plastered_wall_04', scale=3.0, desaturate=True,
                           value=1.25, tint=(0.96, 0.92, 0.84, 1), rough_mult=0.5, coat=0.4, rebuild=rebuild)
    M['ceiling'] = tex_mat('IS - Ceiling Stucco (ivory)', 'white_stucco', scale=2.5, desaturate=True, value=1.25,
                           tint=(1.0, 0.92, 0.78, 1), rebuild=rebuild)
    M['lacquer_ivory'] = solid_mat('IS - Ivory Lacquer Cabinetry', (0.86, 0.83, 0.76, 1), roughness=0.18, coat=1.0, rebuild=rebuild)
    M['lacquer_black'] = solid_mat('IS - Black Piano Lacquer', (0.012, 0.012, 0.014, 1), roughness=0.12, coat=1.0, rebuild=rebuild)
    M['glass'] = solid_mat('IS - Clear Glass', (0.95, 0.97, 0.98, 1), roughness=0.02, transmission=1.0, ior=1.5, rebuild=rebuild)
    M['mirror'] = solid_mat('IS - Silver Mirror', (0.97, 0.97, 0.97, 1), roughness=0.01, metallic=1.0, rebuild=rebuild)
    M['screen'] = solid_mat('IS - OLED Screen (off, glossy black)', (0.004, 0.004, 0.005, 1), roughness=0.05,
                            coat=1.0, rebuild=rebuild)
    M['led_warm'] = solid_mat('IS - LED Warm White 2700K', (1.0, 0.78, 0.52, 1), emission=(1.0, 0.72, 0.42, 1),
                              strength=12.0, rebuild=rebuild)
    M['bulb'] = solid_mat('IS - Vanity Bulb Glow', (1.0, 0.92, 0.8, 1), emission=(1.0, 0.86, 0.66, 1), strength=25.0, rebuild=rebuild)
    M['onyx_glow'] = tex_mat('IS - Backlit Honey Onyx', 'marble_01', scale=1.2, desaturate=True, value=1.0,
                             tint=(1.0, 0.62, 0.22, 1), rough_mult=0.3, coat=0.8, rebuild=rebuild)
    M['steel'] = solid_mat('IS - Brushed Stainless Steel', (0.72, 0.72, 0.74, 1), roughness=0.28, metallic=1.0, rebuild=rebuild)
    M['felt'] = tex_mat('IS - Billiard Felt (emerald)', 'velour_velvet', scale=0.4, desaturate=True, value=0.9,
                        tint=(0.03, 0.22, 0.10, 1), metallic=0.0, rough_mult=1.4, rebuild=rebuild)
    M['porcelain'] = solid_mat('IS - Bone China Porcelain', (0.93, 0.92, 0.89, 1), roughness=0.12, coat=0.6, rebuild=rebuild)
    M['piano_keys'] = solid_mat('IS - Ivory Piano Keys', (0.9, 0.88, 0.82, 1), roughness=0.2, coat=0.5, rebuild=rebuild)
    M['glow_blue'] = solid_mat('IS - Media Ambient Glow (cool)', (0.4, 0.55, 1.0, 1), emission=(0.35, 0.5, 1.0, 1),
                               strength=6.0, rebuild=rebuild)
    _add_emission_from_color(M['onyx_glow'], 3.5)
    return M


def _add_emission_from_color(mat, strength):
    n = mat.node_tree.nodes
    bsdf = next(x for x in n if x.type == 'BSDF_PRINCIPLED')
    link = bsdf.inputs['Base Color'].links
    if link and not bsdf.inputs['Emission Color'].is_linked:
        mat.node_tree.links.new(link[0].from_socket, bsdf.inputs['Emission Color'])
        bsdf.inputs['Emission Strength'].default_value = strength


# ----------------------------------------------------------------------------- geometry

class Mesh:
    """Accumulates bmesh parts with per-part material slots, then writes one object."""

    def __init__(self, name):
        self.name = name
        self.bm = bmesh.new()
        self.mats = []

    def _slot(self, mat):
        if mat not in self.mats:
            self.mats.append(mat)
        return self.mats.index(mat)

    def _finish(self, before, mat, bevel_edges=None, bevel=0.0, segments=2):
        before_verts, before_faces = before
        new_verts = [v for v in self.bm.verts if v not in before_verts]
        if bevel > 0 and new_verts:
            edges = list({e for v in new_verts for e in v.link_edges})
            if bevel_edges is not None:
                edges = [e for e in edges if bevel_edges(e)]
            if edges:
                bmesh.ops.bevel(self.bm, geom=edges, offset=bevel, segments=segments, affect='EDGES',
                                clamp_overlap=True, profile=0.5)
        # Identify this part's faces by identity: bmesh operators (bevel) reset element tags mesh-wide.
        idx = self._slot(mat)
        for f in self.bm.faces:
            if f not in before_faces:
                f.material_index = idx
        return self

    def _begin(self):
        return set(self.bm.verts), set(self.bm.faces)

    def rotate_new(self, before, angle, axis_point, axis):
        """Rotate every vertex created since `before` about an axis through axis_point."""
        verts = [v for v in self.bm.verts if v not in before[0]]
        from mathutils import Matrix as _M
        bmesh.ops.rotate(self.bm, verts=verts, cent=Vector(axis_point), matrix=_M.Rotation(angle, 3, Vector(axis)))

    def box(self, size, center, mat, yaw=0.0, bevel=0.0, segments=2, pitch=0.0):
        before = self._begin()
        geom = bmesh.ops.create_cube(self.bm, size=1.0)
        M = (Matrix.Translation(Vector(center)) @ Matrix.Rotation(yaw, 4, 'Z') @ Matrix.Rotation(pitch, 4, 'X')
             @ Matrix.Diagonal((*size, 1)))
        bmesh.ops.transform(self.bm, matrix=M, verts=geom['verts'])
        return self._finish(before, mat, bevel=bevel, segments=segments)

    def cylinder(self, radius, depth, center, mat, segments=32, radius_top=None, axis=(0, 0, 1), bevel=0.0):
        before = self._begin()
        axis = Vector(axis).normalized()
        rot = axis.to_track_quat('Z', 'Y').to_matrix().to_4x4()
        M = Matrix.Translation(Vector(center)) @ rot
        geom = bmesh.ops.create_cone(self.bm, cap_ends=True, cap_tris=False, segments=segments, radius1=radius,
                                     radius2=radius if radius_top is None else radius_top, depth=depth, matrix=M)
        return self._finish(before, mat, bevel=bevel, segments=2)

    def tube(self, p0, p1, radius, mat, segments=16):
        p0, p1 = Vector(p0), Vector(p1)
        return self.cylinder(radius, (p1 - p0).length, (p0 + p1) / 2, mat, segments, axis=p1 - p0)

    def sphere(self, radius, center, mat, segments=16, rings=8, scale=(1, 1, 1)):
        before = self._begin()
        M = Matrix.Translation(Vector(center)) @ Matrix.Diagonal((*scale, 1))
        geom = bmesh.ops.create_uvsphere(self.bm, u_segments=segments, v_segments=rings, radius=radius, matrix=M)
        return self._finish(before, mat)

    def prism(self, pts, z0, z1, mat, bevel=0.0):
        """Vertical extrusion of a closed 2D polygon (list of (x, y), counter-clockwise)."""
        before = self._begin()
        bot = [self.bm.verts.new((x, y, z0)) for x, y in pts]
        top = [self.bm.verts.new((x, y, z1)) for x, y in pts]
        n = len(pts)
        faces = [self.bm.faces.new(list(reversed(bot))), self.bm.faces.new(top)]
        for i in range(n):
            j = (i + 1) % n
            faces.append(self.bm.faces.new((bot[i], bot[j], top[j], top[i])))
        for f in faces:
            f.tag = False
        return self._finish(before, mat, bevel=bevel)

    def sector(self, a0, a1, r0, r1, z0, z1, mat, step_deg=1.0):
        """Solid annular sector around the craft axis between angles a0..a1 (degrees)."""
        before = self._begin()
        n = max(1, int(math.ceil(abs(a1 - a0) / step_deg)))
        rings = []
        for i in range(n + 1):
            a = math.radians(a0 + (a1 - a0) * i / n)
            ca, sa = math.cos(a), math.sin(a)
            rings.append([self.bm.verts.new((C.x + r * ca, C.y + r * sa, z)) for r, z in
                          ((r0, z0), (r1, z0), (r1, z1), (r0, z1))])
        faces = [self.bm.faces.new(list(reversed(rings[0]))), self.bm.faces.new(rings[-1])]
        for i in range(n):
            a, b = rings[i], rings[i + 1]
            for k in range(4):
                m = (k + 1) % 4
                faces.append(self.bm.faces.new((a[k], b[k], b[m], a[m])))
        for f in faces:
            f.tag = False
        return self._finish(before, mat)

    def profile_sweep(self, profile, path, mat, closed=False):
        """Sweep a 2D profile [(u, z)] along a polyline path of Vectors (u = horizontal offset to the left)."""
        before = self._begin()
        loops = []
        for i, p in enumerate(path):
            a = path[max(i - 1, 0)]
            b = path[min(i + 1, len(path) - 1)]
            t = (b - a); t.z = 0; t.normalize()
            left = Vector((-t.y, t.x, 0))
            loops.append([self.bm.verts.new(p + left * u + Vector((0, 0, z))) for u, z in profile])
        faces = []
        count = len(path) if closed else len(path) - 1
        for i in range(count):
            A, B = loops[i], loops[(i + 1) % len(path)]
            for k in range(len(profile) - 1):
                faces.append(self.bm.faces.new((A[k], B[k], B[k + 1], A[k + 1])))
        for f in faces:
            f.tag = False
        return self._finish(before, mat)

    def build(self, col, location=(0, 0, 0), rotation_z=0.0, smooth_angle=None, uv_scale=1.0, props=None):
        remove_object(self.name)
        bm = self.bm
        bm.normal_update()
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        uv = bm.loops.layers.uv.verify()
        for f in bm.faces:
            n = f.normal
            ax = max(range(3), key=lambda i: abs(n[i]))
            for loop in f.loops:
                co = loop.vert.co
                u, v = ((co.y, co.z), (co.x, co.z), (co.x, co.y))[ax]
                loop[uv].uv = (u / uv_scale, v / uv_scale)
        me = bpy.data.meshes.new(self.name)
        bm.to_mesh(me)
        bm.free()
        for m in self.mats:
            me.materials.append(m)
        if smooth_angle is not None:
            me.shade_smooth()
            me.set_sharp_from_angle(angle=math.radians(smooth_angle))
        ob = bpy.data.objects.new(self.name, me)
        ob.location = location
        ob.rotation_euler.z = rotation_z
        col.objects.link(ob)
        for k, v in (props or {}).items():
            ob[k] = v
        return ob


def local_mesh_at(name):
    """A Mesh whose geometry is authored around the local origin (furniture pivot at floor centre)."""
    return Mesh(name)


# ----------------------------------------------------------------------------- Poly Haven models

def _template_collection(model_id):
    lib = collection(LIBRARY_ROOT)
    for layer in bpy.context.view_layer.layer_collection.children:
        if layer.collection == lib:
            layer.exclude = True
    lib.hide_render = True
    name = 'PH Template - ' + model_id
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
        lib.children.link(col)
        folder = os.path.join(PH, 'models', model_id)
        path = next(os.path.join(folder, f) for f in os.listdir(folder) if f.endswith('.blend'))
        with bpy.data.libraries.load(path, link=False) as (src, dst):
            dst.objects = list(src.objects)
        for ob in dst.objects:
            if ob is None:
                continue
            if ob.name.startswith(('wdg_', 'WGT', 'Sphere_stash')):
                bpy.data.objects.remove(ob, do_unlink=True)
                continue
            col.objects.link(ob)
            ob['polyhaven_asset'] = model_id
            ob['license'] = 'CC0 (polyhaven.com)'
    return col


def place(model_id, name, location, yaw=0.0, scale=1.0, col=None, include=None, exclude=None, recenter=None,
          z_offset=0.0, materials=None):
    """Place a linked-data copy of a Poly Haven model under an empty named `name`.

    include/exclude filter template objects by name substring (sets that ship several variants side by side).
    recenter=True moves the selection's footprint centre and base to the empty's origin (default: when filtered).
    """
    tcol = _template_collection(model_id)
    objs = [o for o in tcol.objects
            if (include is None or any(s in o.name for s in include))
            and (exclude is None or not any(s in o.name for s in exclude))]
    if recenter is None:
        recenter = include is not None
    offset = Matrix.Identity(4)
    if recenter:
        pts = [o.matrix_world @ Vector(c) for o in objs if o.type == 'MESH' for c in o.bound_box]
        cx = (min(p.x for p in pts) + max(p.x for p in pts)) / 2
        cy = (min(p.y for p in pts) + max(p.y for p in pts)) / 2
        offset = Matrix.Translation((-cx, -cy, -min(p.z for p in pts)))
    remove_hierarchy(name)
    root = bpy.data.objects.new(name, None)
    root.empty_display_type = 'PLAIN_AXES'
    root.empty_display_size = 0.25
    root.location = Vector(location) + Vector((0, 0, z_offset))
    root.rotation_euler.z = yaw
    root.scale = (scale, scale, scale)
    root['polyhaven_asset'] = model_id
    (col or bpy.context.scene.collection).objects.link(root)
    mapping = {}
    for o in objs:
        dup = o.copy()
        dup.name = f'{name} | {o.name}'
        (col or bpy.context.scene.collection).objects.link(dup)
        mapping[o] = dup
    for o, dup in mapping.items():
        if o.parent in mapping:
            dup.parent = mapping[o.parent]
            dup.matrix_parent_inverse = o.matrix_parent_inverse.copy()
            dup.matrix_basis = o.matrix_basis.copy()
        else:
            dup.parent = root
            dup.matrix_parent_inverse = Matrix.Identity(4)
            dup.matrix_basis = offset @ o.matrix_world
        for mod in dup.modifiers:
            if getattr(mod, 'object', None) in mapping:
                mod.object = mapping[mod.object]
        for key, mat in (materials or {}).items():
            if key in o.name and dup.type == 'MESH':
                for slot in dup.material_slots:
                    slot.link = 'OBJECT'
                    slot.material = mat
    return root


def remove_hierarchy(name):
    root = bpy.data.objects.get(name)
    if root is None:
        return
    for child in list(root.children_recursive):
        bpy.data.objects.remove(child, do_unlink=True)
    bpy.data.objects.remove(root, do_unlink=True)


# ----------------------------------------------------------------------------- lights & cameras

def light(name, kind, location, energy, col, color=(1.0, 0.82, 0.62), size=0.25, rotation=(0, 0, 0), spot_deg=None,
          specular=1.0):
    remove_object(name)
    data = bpy.data.lights.new(name, kind)
    data.energy = energy
    data.color = color
    data.specular_factor = specular
    if kind == 'AREA':
        data.shape = 'DISK'
        data.size = size
    elif kind in ('POINT', 'SPOT'):
        data.shadow_soft_size = size
    if kind == 'SPOT' and spot_deg:
        data.spot_size = math.radians(spot_deg)
        data.spot_blend = 0.6
    ob = bpy.data.objects.new(name, data)
    ob.location = location
    ob.rotation_euler = rotation
    col.objects.link(ob)
    return ob


def camera(name, location, target, col, lens=18.0):
    remove_object(name)
    data = bpy.data.cameras.new(name)
    data.lens = lens
    data.clip_start = 0.05
    data.clip_end = 400
    ob = bpy.data.objects.new(name, data)
    ob.location = location
    ob.rotation_euler = (Vector(target) - Vector(location)).to_track_quat('-Z', 'Y').to_euler()
    col.objects.link(ob)
    return ob
