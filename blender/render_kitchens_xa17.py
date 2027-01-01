"""Issue #17 kitchen renders on the xa17 master (CPU Cycles, render_one_room recipe).

Two views, one per deck: camera inboard of the bar looking out across the counter
run to the glass, so the kitchen reads against the window as the issue asks.
"""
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

# tag, collection, bay bearing, floor z, window radius, counter radius, bar radius
VIEWS = [('Lower Kitchen', 'Kitchen', 157.5, LD, 26.08, 24.63, 20.48),
         ('Upper Kitchen', '04 - Kitchen', 157.5, MF, 29.30, 27.85, 23.70)]
out = []
for tag, colname, C, Z, r_win, run_r, bar_r in VIEWS:
    col = bpy.data.collections.get(colname)
    cam = L.camera('XA17 Cam ' + tag, L.P(C - 9.0, bar_r - 5.0, Z + 1.62),
                   L.P(C + 3.0, run_r + 0.8, Z + 0.95), col, lens=21.0)
    scn.camera = cam
    path = ROOT + 'recovery_review/kitchens_xa17/%s.png' % tag.replace(' ', '_').lower()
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

with open(ROOT + 'recovery_review/kitchens_xa17_renders.json', 'w') as f:
    json.dump(out, f, indent=1)
print('RENDERS XA17 OK', json.dumps(out))