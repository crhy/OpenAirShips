"""oas-u00: 8 UE screenshots matching the oas-b00 audit views (blender/audit/render_views.py SHOTS).
Run (GPU 1, off-screen):
  UnrealEditor /media/rhy/data/OpenAirShipsUE/OpenAirShips.uproject \
      -ExecCmds="py <this>" -RenderOffScreen -graphicsadapter=1 -vulkan -unattended -nosplash -log
Camera eye/target/lens are the b00 views converted to cartesian (Blender metres); UE cm = *100, y flipped.
FOV per shot from the b00 lens (36 mm sensor). PNGs copied to /media/rhy/data/oas-renders/oas-u00-unreal-walk-audit/.
"""
import unreal, json, os, math, shutil, glob

HERE = os.path.dirname(os.path.abspath(__file__))
TARGET = '/media/rhy/data/oas-renders/oas-u00-unreal-walk-audit'
CX, CY = 0.923723, 0.925320
SD = 18.05
MF = -12.209


def P(a, r, z):
    a = math.radians(a)
    return (CX + r * math.cos(a), CY + r * math.sin(a), z)


# (name, eye, target, lens mm) - identical to blender/audit/render_views.py SHOTS
SHOTS = [
    ('exterior_34', (141.0, -150.0, 62.0), (0.92, 0.92, -2.0), 52.0),
    ('sun_deck', P(200.0, 13.5, SD + 1.65), P(30.0, 12.0, SD + 1.10), 20.0),
    ('bar', P(247.5 + 9.5, 16.0, MF + 1.62), P(247.5 - 4.0, 27.5, MF + 1.05), 24.0),
    ('kitchen', P(150.0, 21.5, MF + 1.70), P(160.0, 28.0, MF + 0.70), 20.0),
    ('bedroom', P(22.5 + 9.5, 16.0, MF + 1.62), P(22.5 - 4.0, 27.5, MF + 1.05), 24.0),
    ('music_studio', P(337.5, 19.0, MF + 1.70), P(337.5, 26.0, MF + 0.60), 22.0),
    ('gym', P(67.5 - 13.0, 21.6, MF + 1.70), P(67.5 + 5.0, 27.2, MF + 1.05), 21.0),
    ('spiral_stair', P(100.0, 12.5, MF + 1.70), P(85.0, 9.0, MF + 0.20), 20.0),
]

ST = {'n': 0, 'i': 0, 'h': None, 'cam': None, 'phase': 0, 'done': []}


def U(p):
    return unreal.Vector(p[0] * 100.0, -p[1] * 100.0, p[2] * 100.0)


def look(e, t):
    d = unreal.Vector(t.x - e.x, t.y - e.y, t.z - e.z)
    L = max(1e-3, (d.x ** 2 + d.y ** 2 + d.z ** 2) ** 0.5)
    yaw = math.degrees(math.atan2(d.y, d.x))
    pitch = math.degrees(math.asin(d.z / L))
    return unreal.Rotator(0.0, pitch, yaw)


def fov_deg(lens_mm):
    return math.degrees(2.0 * math.atan(18.0 / lens_mm))


def copy_latest(name):
    os.makedirs(TARGET, exist_ok=True)
    hits = glob.glob('/media/rhy/data/OpenAirShipsUE/Saved/Screenshots/**/' + name, recursive=True)
    if hits:
        newest = max(hits, key=os.path.getmtime)
        shutil.copy(newest, os.path.join(TARGET, name))
        ST['done'].append(name)
    else:
        unreal.log_warning('SCREENS: %s not found in Saved/Screenshots' % name)


def tick(dt):
    ST['n'] += 1
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    if ST['n'] < 240:
        return
    if ST['cam'] is None:
        ST['cam'] = eas.spawn_actor_from_class(unreal.CameraActor, unreal.Vector(0, 0, 0))
        cc = ST['cam'].get_component_by_class(unreal.CameraComponent)
        pp = cc.get_editor_property('post_process_settings')
        pp.set_editor_property('override_auto_exposure_bias', True)
        pp.set_editor_property('auto_exposure_bias', 1.5)
        cc.set_editor_property('post_process_settings', pp)
        cc.set_editor_property('post_process_blend_weight', 1.0)
    if ST['i'] >= len(SHOTS):
        eas.destroy_actor(ST['cam'])
        try:
            unreal.unregister_slate_post_tick_callback(ST['h'])
        except Exception:
            pass
        unreal.log_warning('SCREENS done %d -> %s' % (len(ST['done']), TARGET))
        unreal.SystemLibrary.quit_editor()
        return
    name, eye, tgt, lens = SHOTS[ST['i']]
    if ST['phase'] == 0:
        e = U(eye)
        t = U(tgt)
        cc = ST['cam'].get_component_by_class(unreal.CameraComponent)
        cc.set_editor_property('field_of_view', fov_deg(lens))
        ST['cam'].set_actor_location_and_rotation(e, look(e, t), False, False)
        les.pilot_level_actor(ST['cam'])
        ST['phase'] = 1
        ST['wait'] = ST['n'] + 90
    elif ST['n'] >= ST['wait'] and ST['phase'] == 1:
        unreal.AutomationLibrary.take_high_res_screenshot(1600, 900, name + '.png', ST['cam'])
        ST['phase'] = 2
        ST['wait'] = ST['n'] + 30
    elif ST['n'] >= ST['wait'] and ST['phase'] == 2:
        les.eject_pilot_level_actor()
        copy_latest(name + '.png')
        ST['i'] += 1
        ST['phase'] = 0


unreal.EditorLoadingAndSavingUtils.load_map('/Game/AirShip/Lvl_AirShip')
ST['h'] = unreal.register_slate_post_tick_callback(tick)