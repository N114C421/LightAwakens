# Stage 4E camera-extremes sweep (L_Village PIE, run with la_4d_monitor.py active). Real Move/Jump input at the extremes:
#   left wall, right wall behind the lighthouse (worst case, not reachable before the lighthouse opens), Platform_B jump, House_2 roof jump, Pit2 fall -> death -> respawn
# Output: FinalArt/_Reports/extremes4e_out.json (pawn + rendered camera extremes per step)
import unreal, os, time, json
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "_Reports", "extremes4e_out.json")
if os.path.exists(OUT): os.remove(OUT)
GS = unreal.GameplayStatics
W = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
pawn = GS.get_player_character(W, 0); cmc = pawn.get_movement_component(); CM = GS.get_player_camera_manager(W, 0)
sub = None
for s in unreal.ObjectIterator(unreal.EnhancedInputLocalPlayerSubsystem): sub = s
MOVE = unreal.load_asset("/Game/LightAwakens/Input/IA_LA_Move"); JUMP = unreal.load_asset("/Game/LightAwakens/Input/IA_LA_Jump")
# (name, teleport target or None, move dir, jump at seconds, duration)
STEPS = [("left_wall", (-500, 140), -1, 1.0, 3.0), ("right_wall_behind_lighthouse", (4650, 140), 1, 1.0, 3.0),
         ("platformB_jump", (2400, 400), 0, 0.6, 2.5), ("house2_roof_jump", (524, 352), 0, 0.6, 2.5), ("pit2", (3062, 120), 0, None, 4.0)]
S = {"i": 0, "t": time.time(), "new": True, "jumped": False, "R": {}, "h": None}
def tick(dt):
    try:
        name, tp, mv, jt, dur = STEPS[S["i"]]; el = time.time() - S["t"]
        if S["new"]:
            pawn.set_actor_location(unreal.Vector(tp[0], 0, tp[1]), False, True); cmc.stop_movement_immediately()
            S["new"] = False; S["jumped"] = False
            S["R"][name] = {"pawn_x": [1e9, -1e9], "pawn_z": [1e9, -1e9], "cam_x": [1e9, -1e9], "cam_z": [1e9, -1e9]}
        if mv: sub.inject_input_vector_for_action(MOVE, unreal.Vector(mv, 0, 0), [], [])
        if jt is not None and el > jt and not S["jumped"]:
            sub.inject_input_vector_for_action(JUMP, unreal.Vector(1, 0, 0), [], []); S["jumped"] = True
        l = pawn.get_actor_location(); c = CM.get_camera_location(); r = S["R"][name]
        for k, v in (("pawn_x", l.x), ("pawn_z", l.z), ("cam_x", c.x), ("cam_z", c.z)):
            r[k] = [round(min(r[k][0], v), 1), round(max(r[k][1], v), 1)]
        if el > dur:
            S["i"] += 1; S["t"] = time.time(); S["new"] = True
            if S["i"] >= len(STEPS):
                unreal.unregister_slate_post_tick_callback(S["h"])
                mm = [a for a in GS.get_all_actors_of_class(W, unreal.Actor) if a.get_class().get_name() == "BP_LA_MissionManager_C"]
                S["R"]["deaths"] = mm[0].get_editor_property("DeathCount") if mm else None
                json.dump(S["R"], open(OUT, "w"), indent=1)
    except Exception:
        import traceback; json.dump({"error": traceback.format_exc()}, open(OUT, "w")); unreal.unregister_slate_post_tick_callback(S["h"])
S["h"] = unreal.register_slate_post_tick_callback(tick)
