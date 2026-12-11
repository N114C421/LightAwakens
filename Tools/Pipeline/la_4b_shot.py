# Stage 4B screenshot helper (run DURING PIE). Uses the engine's own HighResShot path (NOT SlateInspector.Screenshot),
# no slomo freezing. Optionally places the player first, waits in normal time, then takes ONE shot.
#   py la_4b_shot.py <name> [x z]    -> FinalArt/_Reports/shots/<name>.png ; status in _Reports/shot_out.json
import unreal, os, sys, time, json
args = [a for a in sys.argv[1:] if not a.endswith(".py")]
name = args[0]
pos = (float(args[1]), float(args[2])) if len(args) >= 3 else None
REP = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "_Reports")
DIR = os.path.join(REP, "shots"); os.makedirs(DIR, exist_ok=True)
OUT = os.path.join(REP, "shot_out.json")
PNG = os.path.join(DIR, name + ".png").replace("\\", "/")
for f in (OUT, PNG):
    if os.path.exists(f): os.remove(f)
W = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
pawn = unreal.GameplayStatics.get_player_character(W, 0)
if pos:
    pawn.set_actor_location(unreal.Vector(pos[0], 0, pos[1]), False, True)
    pawn.get_movement_component().stop_movement_immediately()
S = {"t": time.time(), "step": 0, "h": None}
def tick(dt):
    el = time.time() - S["t"]
    try:
        if S["step"] == 0 and el > 1.2:
            unreal.SystemLibrary.execute_console_command(W, 'HighResShot 1 filename="%s"' % PNG)
            S["step"] = 1; S["t"] = time.time()
        elif S["step"] == 1 and (os.path.exists(PNG) or el > 6.0):
            l = pawn.get_actor_location(); cm = unreal.GameplayStatics.get_player_camera_manager(W, 0)
            c = cm.get_camera_location()
            json.dump({"cam": [round(c.x, 2), round(c.z, 2)], "fov_or_ortho": cm.get_fov_angle(),"name": name, "png": PNG, "exists": os.path.exists(PNG), "size": os.path.getsize(PNG) if os.path.exists(PNG) else 0,
                       "pawn": [round(l.x, 1), round(l.z, 1)]}, open(OUT, "w"))
            unreal.unregister_slate_post_tick_callback(S["h"])
    except Exception as e:
        json.dump({"error": str(e)}, open(OUT, "w")); unreal.unregister_slate_post_tick_callback(S["h"])
S["h"] = unreal.register_slate_post_tick_callback(tick)
