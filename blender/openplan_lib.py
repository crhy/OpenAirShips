"""Open Plan main floor - shared constants, the near-white palette, and shell builders.

Direction (superseding the earlier 'Imperial Sky Palace' pass): the main floor has
no walls anywhere. Zones are read from furniture grouping, floor finish and level
changes only, with deliberately large empty floor between them. The palette is a
near-white monochrome - texture rather than colour, no gold and no warm metal.
"""
import math
import sys

ROOT = '/media/rhy/data/OpenAirShipsBlender'
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import interior_lib as L  # noqa: E402
from mathutils import Vector  # noqa: E402

C = L.C
FLOOR = L.FLOOR                 # -12.229 structural deck
FIN = L.FIN                     # -12.209 finished floor
# The slab above the main floor is the floor of the hydrogen ballonet space that
# makes the airship fly. It cannot be cut, moved or built into, so the ceiling
# height is fixed: 3.01 m clear. The drama here is horizontal, not vertical.
CEIL = L.CEIL                   # -9.17 structural ceiling / ballonet deck underside
CEIL_FIN = CEIL - 0.03          # -9.20 finished ceiling underside (30 mm plaster layer)
CORE_R = L.CORE_R               # 8.09 central core
R_OUT = 29.85                   # finished floor outer edge
WIN_SILL = -12.02               # upper-deck window sill
WIN_HEAD = -9.28                # upper-deck window head (hull opening)
ROOT_COL = '10 - Main Floor (Open Plan)'

STAIR_UP_OPENING = (85.0, 125.0, 9.5)   # floor opening: stair arriving from the lower deck


def zone(*path):
    return L.collection(ROOT_COL, *path)


def palette(rebuild=False):
    """Near-white monochrome. Everything reads as one material family in different textures."""
    M = {}
    M['oak'] = L.tex_mat('OP - Bleached Oak Plank', 'rectangular_parquet', scale=5.2, desaturate=True,
                         value=1.34, tint=(0.95, 0.915, 0.845, 1), rough_mult=0.65, rough_add=0.16,
                         normal_strength=0.5, rebuild=rebuild)
    M['terrazzo'] = L.tex_mat('OP - Pale Terrazzo', 'terrazzo_tiles', scale=3.0, saturation=0.18,
                              value=1.3, tint=(0.96, 0.95, 0.93, 1), rough_mult=0.5, coat=0.2, rebuild=rebuild)
    M['limestone'] = L.tex_mat('OP - White Limestone (honed)', 'marble_01', scale=3.6, saturation=0.1,
                               value=1.28, tint=(0.97, 0.96, 0.94, 1), rough_mult=0.8, rebuild=rebuild)
    M['plaster'] = L.tex_mat('OP - Bone Lime Plaster', 'plastered_wall_04', scale=3.2, desaturate=True,
                             value=1.42, tint=(0.98, 0.965, 0.935, 1), rough_mult=0.75, rebuild=rebuild)
    M['ceiling'] = L.tex_mat('OP - Ceiling Plaster (chalk)', 'white_stucco', scale=3.0, desaturate=True,
                             value=1.45, tint=(1.0, 0.985, 0.96, 1), rough_mult=0.95, normal_strength=0.3,
                             rebuild=rebuild)
    # Textiles use a narrow duotone rather than a desaturated diffuse map: the raw weave
    # maps to near-black-and-white when desaturated and brightened, which read as harsh plaid.
    M['linen'] = L.tex_mat('OP - Oatmeal Linen', 'wool_boucle', scale=0.9, metallic=0.0,
                           duotone=((0.865, 0.850, 0.815, 1), (0.955, 0.945, 0.925, 1)),
                           duotone_range=(0.10, 0.72), rough_mult=1.1, sheen=0.25,
                           normal_strength=0.35, rebuild=rebuild)
    M['boucle'] = L.tex_mat('OP - Chalk Boucle', 'wool_boucle', scale=0.62, metallic=0.0,
                            duotone=((0.890, 0.880, 0.858, 1), (0.972, 0.966, 0.952, 1)),
                            duotone_range=(0.10, 0.72), rough_mult=1.15, sheen=0.35,
                            normal_strength=0.4, rebuild=rebuild)
    M['wool'] = L.tex_mat('OP - Ivory Wool Rug', 'wool_boucle', scale=2.3, metallic=0.0,
                          duotone=((0.858, 0.842, 0.812, 1), (0.945, 0.936, 0.916, 1)),
                          duotone_range=(0.10, 0.76), rough_mult=1.35, sheen=0.1,
                          normal_strength=0.3, rebuild=rebuild)
    M['pale_metal'] = L.solid_mat('OP - Pale Anodised Aluminium', (0.74, 0.745, 0.75, 1), roughness=0.38,
                                  metallic=1.0, rebuild=rebuild)
    M['bone_lacquer'] = L.solid_mat('OP - Bone Lacquer Joinery', (0.90, 0.885, 0.855, 1), roughness=0.26,
                                    coat=0.6, rebuild=rebuild)
    # Frameless windshield glazing. Deliberately alpha-blended rather than transmissive:
    # EEVEE cannot resolve refraction through these 0.10 m thick curved solids and falls
    # back to a blurred probe, which renders the band as a frosted membrane. Backface
    # culling means you see one sheet of glass, not the solid's far side as well.
    # These render settings live here so that rebuilding the palette cannot undo them.
    M['glass'] = L.solid_mat('OP - Low-Iron Clear Glass', (0.97, 0.985, 0.99, 1), roughness=0.02,
                             transmission=0.0, ior=1.45, alpha=0.09, rebuild=rebuild)
    M['glass'].surface_render_method = 'BLENDED'
    M['glass'].use_backface_culling = True
    M['glass'].use_transparency_overlap = False
    M['screen'] = L.solid_mat('OP - Screen (off)', (0.005, 0.005, 0.006, 1), roughness=0.06, coat=1.0,
                              rebuild=rebuild)
    M['shadow'] = L.solid_mat('OP - Recess Shadow', (0.12, 0.12, 0.125, 1), roughness=0.8, rebuild=rebuild)
    M['mirror'] = L.solid_mat('OP - Mirror', (0.96, 0.965, 0.97, 1), roughness=0.01, metallic=1.0, rebuild=rebuild)
    M['led'] = L.solid_mat('OP - Cove LED 3000K', (1.0, 0.95, 0.88, 1), emission=(1.0, 0.94, 0.86, 1),
                           strength=7.0, rebuild=rebuild)
    return M


# ----------------------------------------------------------------------------- shell builders

def hull_radius(z):
    """Radius of the leaning window line at height z (fitted to the hull envelope)."""
    return L.glass_radius(z)


def curved_pane(m, a0, a1, z0, z1, mat, thickness=0.06, step_deg=1.0, nz=6, inset=0.0):
    """A glass pane that follows the hull's leaning envelope between two angles."""
    bm = m.bm
    before = m._begin()
    na = max(1, int(math.ceil(abs(a1 - a0) / step_deg)))
    shells = []
    for t in (inset, inset + thickness):
        rows = []
        for j in range(nz + 1):
            z = z0 + (z1 - z0) * j / nz
            r = hull_radius(z) - t
            row = []
            for i in range(na + 1):
                a = math.radians(a0 + (a1 - a0) * i / na)
                row.append(bm.verts.new((C.x + r * math.cos(a), C.y + r * math.sin(a), z)))
            rows.append(row)
        shells.append(rows)
    out, inn = shells
    for rows, flip in ((out, False), (inn, True)):
        for j in range(nz):
            for i in range(na):
                q = (rows[j][i], rows[j][i + 1], rows[j + 1][i + 1], rows[j + 1][i])
                bm.faces.new(q[::-1] if flip else q)
    for j in range(nz):                                   # vertical edge caps
        for i in (0, na):
            bm.faces.new((out[j][i], out[j + 1][i], inn[j + 1][i], inn[j][i]))
    for i in range(na):                                   # head and sill caps
        for j in (0, nz):
            bm.faces.new((out[j][i], out[j][i + 1], inn[j][i + 1], inn[j][i]))
    for f in bm.faces:
        f.tag = False
    return m._finish(before, mat)


def curved_bar(m, a0, a1, z0, z1, mat, depth=0.10, width=None, step_deg=2.0, inset=0.0):
    """A slim curved bar (mullion, sill, head rail) following the hull envelope."""
    bm = m.bm
    before = m._begin()
    na = max(1, int(math.ceil(abs(a1 - a0) / step_deg)))
    rows = []
    for j, z in enumerate((z0, z1)):
        for t in (inset, inset + depth):
            row = []
            r = hull_radius(z) - t
            for i in range(na + 1):
                a = math.radians(a0 + (a1 - a0) * i / na)
                row.append(bm.verts.new((C.x + r * math.cos(a), C.y + r * math.sin(a), z)))
            rows.append(row)
    b0, b1, t0, t1 = rows                                 # bottom-outer, bottom-inner, top-outer, top-inner
    for i in range(na):
        bm.faces.new((b0[i], b0[i + 1], b1[i + 1], b1[i]))
        bm.faces.new((t1[i], t1[i + 1], t0[i + 1], t0[i]))
        bm.faces.new((b0[i], t0[i], t0[i + 1], b0[i + 1]))
        bm.faces.new((b1[i + 1], t1[i + 1], t1[i], b1[i]))
    for i in (0, na):                                      # end caps
        bm.faces.new((b0[i], b1[i], t1[i], t0[i]))
    for f in bm.faces:
        f.tag = False
    return m._finish(before, mat)


def palette_colour(rebuild=False):
    """Colour, wood, pattern and appliance materials - the lived-in family layer.

    The near-white shell stays as the background; these are the things a household
    actually brings aboard, so they are chosen to look separately acquired rather
    than specified as one system.
    """
    M = {}
    # --- woods
    M['walnut'] = L.tex_mat('OP - Walnut', 'black_walnut_veneer_01', scale=1.3, saturation=0.95,
                            value=0.78, rough_mult=0.6, coat=0.2, rebuild=rebuild)
    M['oak_honey'] = L.tex_mat('OP - Honey Oak', 'rectangular_parquet', scale=2.1, saturation=0.85,
                               value=1.02, rough_mult=0.85, rebuild=rebuild)
    M['cherry'] = L.tex_mat('OP - Cherry', 'lacquered_cherry_wood', scale=1.4, saturation=0.9,
                            value=0.95, rough_mult=0.5, coat=0.3, rebuild=rebuild)
    # --- upholstery (matte wool weave)
    def _fab(name, tint, scale=0.55, sheen=0.3):
        return L.tex_mat(name, 'wool_boucle', scale=scale, desaturate=True, value=1.0,
                         tint=tint, metallic=0.0, sheen=sheen, normal_strength=0.5, rebuild=rebuild)
    M['fab_olive'] = _fab('OP - Wool (olive)', (0.20, 0.24, 0.13, 1))
    M['fab_terracotta'] = _fab('OP - Wool (terracotta)', (0.56, 0.26, 0.17, 1))
    M['fab_ochre'] = _fab('OP - Wool (ochre)', (0.70, 0.48, 0.14, 1))
    M['fab_indigo'] = _fab('OP - Wool (indigo)', (0.10, 0.15, 0.30, 1))
    M['fab_sage'] = _fab('OP - Wool (sage)', (0.42, 0.50, 0.40, 1))
    M['fab_clay'] = _fab('OP - Wool (clay)', (0.66, 0.50, 0.40, 1))
    M['fab_cream'] = _fab('OP - Wool (cream)', (0.84, 0.79, 0.68, 1))
    M['velvet_teal'] = L.tex_mat('OP - Velvet (teal)', 'velour_velvet', scale=0.6, desaturate=True,
                                 value=1.0, tint=(0.09, 0.30, 0.31, 1), metallic=0.0, sheen=0.4,
                                 rebuild=rebuild)
    M['velvet_plum'] = L.tex_mat('OP - Velvet (plum)', 'velour_velvet', scale=0.6, desaturate=True,
                                 value=1.0, tint=(0.34, 0.16, 0.26, 1), metallic=0.0, sheen=0.4,
                                 rebuild=rebuild)
    # --- patterned rugs, each a different weave and colourway
    def _rug(name, tex, dark, light, scale, rng=(0.18, 0.62)):
        return L.tex_mat(name, tex, scale=scale, metallic=0.0, duotone=(dark, light),
                         duotone_range=rng, rough_mult=1.35, sheen=0.08, normal_strength=0.3,
                         rebuild=rebuild)
    M['rug_indigo'] = _rug('OP - Rug (indigo & cream)', 'quatrefoil_jacquard_fabric',
                           (0.06, 0.10, 0.24, 1), (0.87, 0.84, 0.76, 1), 2.0)
    M['rug_terracotta'] = _rug('OP - Rug (terracotta & sand)', 'floral_jacquard',
                               (0.47, 0.20, 0.13, 1), (0.89, 0.81, 0.68, 1), 2.4)
    M['rug_sage'] = _rug('OP - Rug (sage & chalk)', 'quatrefoil_jacquard_fabric',
                         (0.24, 0.32, 0.23, 1), (0.86, 0.86, 0.79, 1), 1.7)
    M['rug_ochre'] = _rug('OP - Rug (ochre & ivory)', 'floral_jacquard',
                          (0.62, 0.42, 0.12, 1), (0.91, 0.87, 0.77, 1), 2.2)
    M['rug_rust'] = _rug('OP - Rug (rust & charcoal)', 'floral_jacquard',
                         (0.16, 0.15, 0.16, 1), (0.66, 0.34, 0.20, 1), 2.6)
    M['rug_denim'] = _rug('OP - Rug (denim stripe)', 'quatrefoil_jacquard_fabric',
                          (0.17, 0.26, 0.40, 1), (0.83, 0.84, 0.82, 1), 3.0)
    # --- appliances and hard finishes
    M['steel'] = L.solid_mat('OP - Brushed Stainless Steel', (0.70, 0.71, 0.72, 1), roughness=0.24,
                             metallic=1.0, rebuild=rebuild)
    M['steel_dark'] = L.solid_mat('OP - Dark Stainless', (0.34, 0.35, 0.36, 1), roughness=0.3,
                                  metallic=1.0, rebuild=rebuild)
    M['hob_glass'] = L.solid_mat('OP - Hob Ceramic Glass', (0.026, 0.026, 0.030, 1), roughness=0.07,
                                 coat=1.0, rebuild=rebuild)
    M['black'] = L.solid_mat('OP - Matte Black', (0.045, 0.045, 0.050, 1), roughness=0.55, rebuild=rebuild)
    M['worktop'] = L.tex_mat('OP - Worktop (warm stone)', 'marble_01', scale=2.6, saturation=0.45,
                             value=1.05, tint=(0.88, 0.84, 0.76, 1), rough_mult=0.55, coat=0.25,
                             rebuild=rebuild)
    M['splash'] = L.tex_mat('OP - Kitchen Splashback Tile', 'marble_mosaic_tiles', scale=0.9,
                            saturation=0.6, value=1.05, tint=(0.80, 0.84, 0.82, 1), rebuild=rebuild)
    # --- photographs: muted print tones, read as photos at room distance
    for key, col in (('photo_a', (0.45, 0.40, 0.34, 1)), ('photo_b', (0.30, 0.36, 0.42, 1)),
                     ('photo_c', (0.56, 0.47, 0.38, 1)), ('photo_d', (0.34, 0.40, 0.33, 1)),
                     ('photo_e', (0.50, 0.42, 0.44, 1)), ('photo_f', (0.38, 0.38, 0.42, 1))):
        M[key] = L.solid_mat('OP - Photograph ' + key[-1].upper(), col, roughness=0.35,
                             coat=0.5, rebuild=rebuild)
    return M
