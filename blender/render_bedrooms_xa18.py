"""Three issue #18 bedroom renders on the xa18 master (CPU Cycles, render_one_room recipe)."""
import bpy, sys, json
ROOT = '/media/rhy/data/OpenAirShipsBlender/'
sys.path.insert(0, ROOT)
import interior_lib as L

LD = -15.3934 + 0.020
MF = -12.209
scn = bpy.context.scene
scn.render.engine = 'CYCLES'
scn.cycles.device = 'CPU'
scn.cycles.samples = 48
scn.cycles.use_denoising = True
scn.render.use_simplify = True
scn.cycles.texture_limit_render = '1024'
scn.render.resolution_x = 1280
scn.render.resolution_y = 720

VIEWS = [('Bedroom One', 67.5, LD, 26.08), ('Bedroom Two', 247.5, LD, 26.08),
         ('Master Suite', 22.5, MF, 29.30)]
out = []
for tag, C, Z, r_win in VIEWS:
    col = bpy.data.collections.get('01 - Master Suite' if tag == 'Master Suite' else tag)
    cam = L.camera('XA18 Cam ' + tag, L.P(C + 11.5, r_win - 2.9, Z + 1.66),
                   L.P(C - 7.0, r_win - 10.9, Z + 1.05), col, lens=21.0)
    scn.camera = cam
    path = ROOT + 'recovery_review/bedrooms_xa18/%03d_%s.png' % (int(C), tag.replace(' ', '_').lower())
    scn.render.filepath = path
    print('>>> rendering', tag)
    sys.stdout.flush()
    bpy.ops.render.render(write_still=True)
    img = bpy.data.images.load(path)
    px = list(img.pixels)
    n = len(px) // 4
    lum = sum((px[i] + px[i + 1] + px[i + 2]) / 3.0 for i in range(0, len(px), 4)) / n * 255.0
    bpy.data.images.remove(img)
    out.append({'tag': tag, 'png': path, 'mean_luminance': round(lum, 1)})
    print('>>> OK', tag, round(lum, 1))
    sys.stdout.flush()

with open(ROOT + 'recovery_review/bedrooms_xa18_renders.json', 'w') as f:
    json.dump(out, f, indent=1)
print('RENDERS XA18 OK', json.dumps(out))