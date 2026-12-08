"""Run modeling commands inside a visible Blender session.

The bridge polls a local command file. Codex updates that file when performing a
visible modeling pass, and Blender executes it on its main thread so viewport
changes appear immediately.
"""

import bpy
import os
import traceback


PROJECT_DIR = "/media/rhy/data/OpenAirShipsBlender"
COMMAND_FILE = os.path.join(PROJECT_DIR, ".blender_live_command.py")
STATUS_FILE = os.path.join(PROJECT_DIR, ".blender_live_status.txt")
last_modified = None


def write_status(message):
    with open(STATUS_FILE, "w", encoding="utf-8") as handle:
        handle.write(message)


def poll_command_file():
    global last_modified
    try:
        modified = os.path.getmtime(COMMAND_FILE)
    except FileNotFoundError:
        return 0.4

    if modified == last_modified:
        return 0.4
    last_modified = modified

    try:
        namespace = {"bpy": bpy, "__file__": COMMAND_FILE, "__name__": "__blender_live_command__"}
        with open(COMMAND_FILE, "r", encoding="utf-8") as handle:
            source = handle.read()
        exec(compile(source, COMMAND_FILE, "exec"), namespace)
        bpy.context.scene["live_session_last_result"] = "Command completed"
        write_status("READY: command completed")
    except Exception:
        details = traceback.format_exc()
        bpy.context.scene["live_session_last_result"] = "Command failed; see live status"
        write_status("ERROR:\n" + details)
        print(details)
    return 0.4


bpy.context.scene["live_session"] = "Active - watching project live-command channel"
write_status("READY: visible Blender live session active")
bpy.app.timers.register(poll_command_file, first_interval=0.4, persistent=True)
print("OPENAIRSHIPS LIVE SESSION ACTIVE")
