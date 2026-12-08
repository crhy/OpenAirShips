"""Host-side analysis of deck_scan.json + dumped slab meshes. No Blender."""
import json, math, collections

RR = '/media/rhy/data/OpenAirShipsBlender/recovery_review'
CX, CY = 0.923723, 0.925320

def polar(x, y):
    dx, dy = x - CX, y - CY
    return math.hypot(dx, dy), math.degrees(math.atan2(dy, dx)) % 360

ds = json.load(open(RR + '/deck_scan.json'))
slab = json.load(open(RR + '/main_slab_mesh.json'))

# --- main slab holes: sample which angle/r cells inside the annulus lack slab ---
# Build polar grid from slab verts is hard; instead use hit data:
# For each ang (1deg), r 0.5..43 step .5: check if a slab vert is near? Too heavy.
# Better: slab has 2896 verts; rasterize its projection by angular bins at annular bands,
# but cleanest is: we already have slab bbox rmax 29.85. The VOID r28-30 was from the
# OLD floor map (ray_cast through 21mm-thick slab at 1°x0.5m from window artifacts).
# Decisive test: does slab mesh cover r 28..29.85? Compute radial coverage per 2° bin.
cov = collections.defaultdict(set)   # ang_bin -> set of r (binned to 0.5)
for v in slab:
    r, a = polar(v[0], v[1])
    cov[int(a // 2) * 2].add(round(r, 2))
missing = {}
for bin2 in range(0, 360, 2):
    rs = sorted(cov.get(bin2, []))
    if not rs:
        missing[bin2] = [[0.5, 29.85]]
        continue
    # gaps
    gaps = []
    prev = rs[0]
    for r in rs[1:]:
        if r - prev > 1.0:
            gaps.append([prev, r])
        prev = r
    if rs[0] > 0.6:
        gaps.insert(0, [0.5, rs[0]])
    if rs[-1] < 29.7:
        gaps.append([rs[-1], 29.85])
    only = [g for g in gaps if g[0] < 12 and g[1] > 3]
    if gaps:
        missing[bin2] = gaps

# holes in the CENTRAL disk (r < 8.1 expected central pit)
print('MAIN SLAB coverage gaps by 2-degree bin (r ranges):')
n_gap = 0
for b in range(0, 360, 2):
    if b in missing:
        n_gap += 1
        # only print unusual ones (not the central disk)
        unusual = [g for g in missing[b] if g[1] > 9.0 or g[0] < 7.5]
        if unusual:
            print('  ang %3d: %s' % (b, '  '.join('[%.1f-%.1f]' % g for g in unusual)))
print('total bins with gaps: %d (central disk pit expected at ~r<8.1)' % n_gap)

# --- hull scans ---
hm = ds['hull_main']   # ang -> list of [r, z, obj], cast radially at z=-12.209 from center
hl = ds['hull_low']    # at z=-15.3734
print('\nHULL @ main floor level (z=-12.209): first hit r per angle (sample):')
first = {}
for a, hits in hm.items():
    first[int(a)] = (hits[0][0], hits[0][2]) if hits else None
for a in range(0, 360, 15):
    print('  %3d: %s' % (a, first.get(a)))
# min/max of first-hit r
rs = [h[0] for h in first.values() if h]
print('first-hit r range: %.2f .. %.2f' % (min(rs), max(rs)))
# which object is first hit
objs = collections.Counter(h[1] for h in first.values() if h)
print('first-hit objects:', objs.most_common())

print('\nHULL @ lower floor level (z=-15.3734): first hit r per angle (sample):')
firstl = {}
for a, hits in hl.items():
    firstl[int(a)] = (hits[0][0], hits[0][2]) if hits else None
for a in range(0, 360, 15):
    print('  %3d: %s' % (a, firstl.get(a)))
rl = [h[0] for h in firstl.values() if h]
print('first-hit r range: %.2f .. %.2f' % (min(rl), max(rl)))
objsl = collections.Counter(h[1] for h in firstl.values() if h)
print('first-hit objects:', objsl.most_common())

# --- ceiling above outer ring ---
ceil = ds['ceiling']
cen = collections.Counter()
none_cnt = 0
for k, v in ceil.items():
    if v is None:
        none_cnt += 1
    else:
        cen[v[1]] += 1
print('\nCEILING scan (r 28..50, z -8..-12.5): None (open below) cells: %d/%d' % (none_cnt, len(ceil)))
print('ceiling objects:', cen.most_common(10))
# per-angle: coverage of r 28..30 by ANY ceiling
cover30 = collections.defaultdict(list)
for k, v in ceil.items():
    if v:
        a, ri = k.split('|')
        r = int(ri) / 2
        if 28.0 <= r <= 30.0:
            cover30[int(a)].append(r)
no_cover = [a for a in range(0, 360, 3) if not cover30[a]]
print('angles with NO ceiling in r28..30:', len(no_cover), no_cover[:30])
