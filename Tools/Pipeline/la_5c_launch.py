# Stage 5C test launcher (editor-only): open <map>, then run <script> as soon as the new PIE world has ticked ~0.3 s
# (new world detected by its game time restarting).
#   py la_5c_launch.py L_Village "C:/.../la_5c_village_test.py"
import unreal, sys, runpy
MAP, SCRIPT = sys.argv[1], sys.argv[2]
DELAY = float(sys.argv[3]) if len(sys.argv) > 3 else 0.3     # game seconds after the new world starts
ES = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
GS = unreal.GameplayStatics
st = {"last": GS.get_time_seconds(ES.get_game_world()), "reset": False}
unreal.SystemLibrary.execute_console_command(ES.get_game_world(), "open " + MAP)
def tick(dt):
    W = ES.get_game_world()
    try:
        t = GS.get_time_seconds(W)
        if t < st["last"] - 0.5: st["reset"] = True      # game time restarted = the new world is running (same path when reloading the same map)
        st["last"] = t
        if st["reset"] and MAP in W.get_path_name() and t > DELAY:
            unreal.unregister_slate_post_tick_callback(st["h"])
            sys.argv = [SCRIPT]; runpy.run_path(SCRIPT, run_name="__main__")
    except Exception:
        pass
st["h"] = unreal.register_slate_post_tick_callback(tick)
