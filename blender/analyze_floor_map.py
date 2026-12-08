"""Analyze floor_map.json: per-angle, what the up-cast actually hit at each radius.
Categorize: floor-ish (name has Floor/Deck/Carpet?), sub-floor hit (hit below origin window),
furniture/higher object, or VOID."""
import json

ROOT = '/media/rhy/data/OpenAirShipsBlender'
rep = json.load(open(ROOT + '/recovery_review/floor_map.json'))

for tag, dat in rep.items():
    z_floor = dat['z_floor']
    cells = {}
    for k, v in dat['cells'].items():
        ang, r = (float(x) for x in k.split('|'))
        cells[(int(ang), r)] = v
    angs = sorted(set(a for a, r in cells))
    radii = sorted(set(r for a, r in cells))
    print('=' * 20, tag, 'z=%.3f' % z_floor, '=' * 20)
    # per-angle categorize
    for ang in angs:
        cats = {}
        for r in radii:
            v = cells.get((ang, r))
            if v is None:
                continue
            if 'note' not in v:
                cats['FLOOR'] = cats.get('FLOOR', []) + [r]
            elif v['note'] == 'void':
                cats['void'] = cats.get('void', []) + [r]
            else:
                cats['above'] = cats.get('above', []) + [r]
        def fmt(lst):
            if not lst:
                return '  -'
            # compress to ranges
            out, s, p = [], lst[0], lst[0]
            for x in lst[1:]:
                if x <= p + 1e-9:
                    continue
                out.append('%.1f' % s if s == p else '%.1f-%.1f' % (s, p))
                s, p = x, x
            out.append('%.1f' % s if s == p else '%.1f-%.1f' % (s, p))
            return ' '.join(out)
        parts = []
        for c in ('FLOOR', 'above', 'void'):
            if c in cats:
                parts.append('%s: %s' % (c, fmt(cats[c])))
        print('ang %3d: %s' % (ang, '  |  '.join(parts)))
    # void spans across all angles at key radii: how common is a hole at r?
    print('\nHOLE FREQUENCY (of %d angles):' % len(angs))
    for r in (2.0, 4.0, 6.0, 8.0, 10.0, 12.0, 14.0, 16.0, 18.0, 20.0, 22.0, 24.0, 26.0, 28.0, 30.0):
        n_void = sum(1 for a in angs if cells.get((a, r), {}).get('note') == 'void')
        n_floor = sum(1 for a in angs if 'note' not in cells.get((a, r), {}))
        print('  r=%3.0f: void %2d  floor %2d  other %2d' % (r, n_void, n_floor, len(angs) - n_void - n_floor))
    # what objects appear as 'above' or floor
    objcount = {}
    for v in dat['cells'].values():
        if v.get('obj'):
            objcount[v['obj']] = objcount.get(v['obj'], 0) + 1
    print('\nTOP OBJECTS:', sorted(objcount.items(), key=lambda kv: -kv[1])[:12])

print('ANALYSIS DONE')
