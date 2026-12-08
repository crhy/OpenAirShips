"""oas-u00 in-game probe: what Python can do in -game -RenderOffScreen mode. Read-only.
Run: UnrealEditor <uproject> /Game/AirShip/Lvl_AirShip -game -RenderOffScreen -graphicsadapter=1
     -vulkan -unattended -nosplash -ExecCmds="py <this>"
Writes out/probe_game.json then quits."""
import unreal, json, os

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out', 'probe_game.json')
res = {}
ST = {'n': 0, 'h': None}

def finish():
    try:
        unreal.unregister_slate_post_tick_callback(ST['h'])
    except Exception as e:
        res['unreg_err'] = str(e)
    with open(OUT, 'w') as f:
        json.dump(res, f, indent=1)
    unreal.log_warning('PROBE-GAME done -> %s' % OUT)
    try:
        unreal.SystemLibrary.quit_editor()
    except Exception as e:
        res['quit_err'] = str(e)

def tick(dt):
    ST['n'] += 1
    if ST['n'] < 120:
        return
    try:
        res['n_ticks'] = ST['n']
        res['unreal_fns'] = [a for a in dir(unreal) if any(
            k in a.lower() for k in ('world', 'player', 'controller', 'pawn', 'quit'))]
        w = None
        for fname in ('get_game_world', 'get_world', 'get_main_world'):
            f = getattr(unreal, fname, None)
            if f:
                try:
                    w = f()
                    res['world_fn'] = fname
                    break
                except Exception as e:
                    res[fname + '_err'] = str(e)
        res['world'] = w.get_name() if w else None
        if w:
            res['world_spawn_attrs'] = [a for a in dir(w) if 'spawn' in a.lower()]
            res['world_kill_attrs'] = [a for a in dir(w) if 'kill' in a.lower()]
            res['world_setting_attrs'] = [a for a in dir(w) if 'setting' in a.lower()]
            res['world_game_attrs'] = [a for a in dir(w) if 'game' in a.lower()][:40]
        for fname in ('get_player_controller', 'get_player_controller_0', 'get_game_player_controller'):
            f = getattr(unreal, fname, None)
            if f:
                try:
                    pc = f(0) if fname != 'get_game_player_controller' else f()
                    res[fname] = pc.get_class().get_name() if pc else None
                    if pc:
                        pawn = pc.get_pawn()
                        res['pawn'] = pawn.get_class().get_name() if pawn else None
                        if pawn:
                            res['pawn_move_attrs'] = [a for a in dir(pawn) if any(
                                k in a.lower() for k in ('movement', 'input', 'teleport', 'k2_'))][:40]
                        break
                except Exception as e:
                    res[fname + '_err'] = str(e)
        res['gs_spawn_attrs'] = [a for a in dir(unreal.GameplayStatics) if 'spawn' in a.lower()] \
            if hasattr(unreal, 'GameplayStatics') else []
        finish()
    except Exception as e:
        res['tick_err'] = repr(e)
        finish()

unreal.register_slate_post_tick_callback(tick)