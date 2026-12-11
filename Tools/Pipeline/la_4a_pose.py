# Stage 4A preview helper, run DURING PIE. Puts the player in a pose with real injected input, then freezes time
# (slomo) so a screenshot can be taken. usage: py la_4a_pose.py <idle|run|runleft|jump|unfreeze> [x] [z]
# Writes FinalArt/_Reports/pose_out.json with pawn + camera location for cropping.
import unreal, os, sys, time, json
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), "_Reports", "pose_out.json")
args = [a for a in sys.argv[1:] if not a.endswith(".py")]
mode = args[0] if args else "idle"
GS = unreal.GameplayStatics
W = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
pawn = GS.get_player_character(W, 0); pc = GS.get_player_controller(W, 0)
cmc = pawn.get_movement_component(); spr = pawn.get_editor_property("sprite")
sub = None
for s in unreal.ObjectIterator(unreal.EnhancedInputLocalPlayerSubsystem): sub = s
MOVE = unreal.load_asset("/Game/LightAwakens/Input/IA_LA_Move"); JUMP = unreal.load_asset("/Game/LightAwakens/Input/IA_LA_Jump")
def con(c): unreal.SystemLibrary.execute_console_command(W, c)
def dump(extra=None):
    cam = pc.player_camera_manager.get_camera_location(); l = pawn.get_actor_location(); f = spr.get_flipbook()
    d = {"mode": mode, "pawn": [l.x, l.z], "cam": [cam.x, cam.z], "flipbook": f.get_name() if f else None,
         "frame": spr.get_playback_position_in_frames(), "yaw": pc.get_control_rotation().yaw, "falling": cmc.is_falling(),
         "ortho_width": pc.player_camera_manager.get_ortho_width() if hasattr(pc.player_camera_manager, "get_ortho_width") else 2000}
    if extra: d.update(extra)
    json.dump(d, open(OUT, "w"), indent=1)
if os.path.exists(OUT): os.remove(OUT)
if mode == "unfreeze":
    con("slomo 1"); dump()
else:
    con("slomo 1")
    if len(args) >= 3:
        pawn.set_actor_location(unreal.Vector(float(args[1]), 0, float(args[2])), False, True); cmc.stop_movement_immediately()
    # (settle s, move dir, move duration, jump at, freeze at)  times from start of action
    P = {"idle": (1.2, 0, 0, None, 0.95), "run": (0.6, 1, 2.0, None, 0.62), "runleft": (0.6, -1, 2.0, None, 0.62),
         "jump": (0.6, 1, 2.0, 0.2, 0.48)}[mode]
    S = {"t0": time.time(), "jumped": False, "h": None}
    def tick(dt):
        try:
            el = time.time() - S["t0"] - P[0]
            if el < 0: return
            if P[1] and el < P[2]: sub.inject_input_vector_for_action(MOVE, unreal.Vector(P[1], 0, 0), [], [])
            if P[3] is not None and el >= P[3] and not S["jumped"]:
                sub.inject_input_vector_for_action(JUMP, unreal.Vector(1, 0, 0), [], []); S["jumped"] = True
            if el >= P[4]:
                con("slomo 0.0001"); unreal.unregister_slate_post_tick_callback(S["h"]); dump()
        except Exception:
            import traceback; unreal.unregister_slate_post_tick_callback(S["h"]); dump({"error": traceback.format_exc()})
    S["h"] = unreal.register_slate_post_tick_callback(tick)
