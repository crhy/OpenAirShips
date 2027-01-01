"""xa8 regression tests for walk_test.py (issue #8 comments). Standalone: python3 test_walk_test.py [walk_test.py].

Scenario 1 (jordanchua07-glitch): a machine without the external walk_lines.json must still run
the 6 non-helix routes; helix routes report missing-lanes instead of killing the run at import.
Scenario 2 (016-ops): foliage actors must go into the capsule trace ignore list, so hits continue
past a plant to the wall/floor behind it instead of ending on the prop.
"""
import importlib.util, json, os, shutil, sys, tempfile, types

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, 'walk_test.py')


class Vec:
    def __init__(self, x, y, z):
        self.x, self.y, self.z = x, y, z


class Nrm:
    def __init__(self, x, y, z):
        self.x, self.y, self.z = x, y, z


class Actor:
    def __init__(self, lab):
        self._lab = lab

    def get_actor_label(self):
        return self._lab


class Hit:
    """capsule_trace_multi hit; to_tuple() index 1 = parametric t, 7 = normal, 9 = actor."""
    def __init__(self, nrm, actor):
        self._t = (0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, nrm, 0.0, actor)

    def to_tuple(self):
        return self._t


def make_unreal(actors, trace_hits):
    unreal = types.ModuleType('unreal')
    unreal.TraceTypeQuery = types.SimpleNamespace(TRACE_TYPE_QUERY1=1)
    unreal.DrawDebugTrace = types.SimpleNamespace(NONE=0)
    unreal.Vector = Vec
    unreal.EditorActorSubsystem = type('EditorActorSubsystem', (), {})
    unreal.UnrealEditorSubsystem = type('UnrealEditorSubsystem', (), {})

    class EAS:
        def get_all_level_actors(self):
            return actors

    class UES:
        def get_editor_world(self):
            return object()

    subs = {unreal.EditorActorSubsystem: EAS(), unreal.UnrealEditorSubsystem: UES()}
    unreal.get_editor_subsystem = lambda cls: subs[cls]

    class SysLib:
        @staticmethod
        def capsule_trace_multi(world, start, end, radius, half_height, ttype, b, ignore, dbg, b2):
            SysLib.last_ignore = ignore
            return trace_hits

        @staticmethod
        def quit_editor():
            pass

    unreal.SystemLibrary = SysLib
    unreal.EditorLoadingAndSavingUtils = types.SimpleNamespace(load_map=lambda p: None)
    unreal.register_slate_post_tick_callback = lambda fn: 1
    unreal.unregister_slate_post_tick_callback = lambda h: None
    unreal.log_warning = lambda m: None
    return unreal


def load_wt(tmp, unreal_stub, routes_patch=None):
    shutil.copy(SRC, os.path.join(tmp, 'walk_test.py'))
    routes = json.load(open(os.path.join(HERE, 'routes.json')))
    if routes_patch:
        routes.update(routes_patch)
    with open(os.path.join(tmp, 'routes.json'), 'w') as f:
        json.dump(routes, f)
    sys.modules['unreal'] = unreal_stub
    spec = importlib.util.spec_from_file_location('walk_test_xa8', os.path.join(tmp, 'walk_test.py'))
    wt = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(wt)
    return wt


fails = []


def check(name, cond, detail=''):
    print(('PASS' if cond else 'FAIL') + ' ' + name + ((' - ' + detail) if detail and not cond else ''))
    if not cond:
        fails.append(name)


# Scenario 1: no walk_lines.json anywhere (jordanchua's Windows case).
tmp = tempfile.mkdtemp(prefix='xa8_wt1_')
floor_hit = [Hit(Nrm(0, 0, 1), Actor('Deck'))]
wt = load_wt(tmp, make_unreal([], floor_hit),
             routes_patch={'helix_source': '/nonexistent/walk_lines.json'})
check('import survives missing walk_lines.json', True)
ring = next(r for r in wt.ROUTES['routes'] if r['name'] == 'main_ring')
pts = wt.resample(wt.expand(ring))
check('non-helix route expands without the file', len(pts) == 217, 'got %d' % len(pts))
res = wt.walk_route(object(), ring, [])
check('non-helix route walks without the file', res['result'] == 'reached', res['result'])
helix = next(r for r in wt.ROUTES['routes'] if r['name'] == 'helix1_up')
res = wt.walk_route(object(), helix, [])
check('helix route reports missing-lanes, not a crash',
      res['result'] == 'missing-lanes' and 'walk_lines.json' in res.get('error', ''), res['result'])
shutil.rmtree(tmp)

# Scenario 1b: vendored repo copy is used when present.
tmp = tempfile.mkdtemp(prefix='xa8_wt1b_')
shutil.copy(os.path.join(HERE, 'walk_lines.json'), os.path.join(tmp, 'walk_lines.json'))
wt = load_wt(tmp, make_unreal([], floor_hit),
             routes_patch={'helix_source': '/nonexistent/walk_lines.json'})
helix = next(r for r in wt.ROUTES['routes'] if r['name'] == 'helix1_up')
pts = wt.expand(helix)
check('vendored walk_lines.json feeds helix routes', len(pts) == 249, 'got %d' % len(pts))
shutil.rmtree(tmp)

# Scenario 2: foliage in the trace ignore list (016-ops).
tmp = tempfile.mkdtemp(prefix='xa8_wt2_')
potted = Actor('Potted_Calathea')
wall = Actor('Wall')
unreal_stub = make_unreal([potted, wall], [Hit(Nrm(0, 0, 1), Actor('Deck'))])
wt = load_wt(tmp, unreal_stub)
fol = wt.foliage_actors(object())
check('foliage_actors finds the plant', [a.get_actor_label() for a in fol] == ['Potted_Calathea'])
lab = wt.floor_support(object(), [0.0, 0.0, 0.0], fol)
check('floor_support passes foliage in the ignore list',
      unreal_stub.SystemLibrary.last_ignore == fol, repr(unreal_stub.SystemLibrary.last_ignore))
check('floor_support still finds the floor', lab == 'Deck', str(lab))
wall_hit = [Hit(Nrm(-1, 0, 0), wall)]
unreal_stub2 = make_unreal([potted, wall], wall_hit)
os.makedirs(tmp + '_b', exist_ok=True)
wt2 = load_wt(tmp + '_b', unreal_stub2)
lab = wt2.step_block(object(), [0.0, 0.0, 0.0], [0.5, 0.0, 0.0], [potted])
check('step_block passes foliage in the ignore list',
      unreal_stub2.SystemLibrary.last_ignore == [potted])
check('step_block sees the wall behind the plant', lab == 'Wall', str(lab))
shutil.rmtree(tmp)
shutil.rmtree(tmp + '_b')

print('%d/%d passed' % (10 - len(fails), 10))
sys.exit(1 if fails else 0)