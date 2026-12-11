# Stage 4C PIE checks (run DURING PIE). Output: FinalArt/_Reports/checks4c_<mode>_out.json
#   py la_4c_checks.py walls    -> real Move input into Wall_L then Wall_R for 1.5 s each; records the extreme pawn X
#                                  (must stop at wall face +- capsule radius 22) and that the pawn never falls
#   py la_4c_checks.py moving   -> L_Village: samples MovingPlatform_1 every tick for 6 s: HDVisual world X/Z minus collision
#                                  box world X/Z (must stay 0), plus min/max X of the platform (motion range unchanged)
import unreal, os, sys, time, json
args = [a for a in sys.argv[1:] if not a.endswith(".py")]
mode = args[0] if args else "walls"
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "_Reports", "checks4c_%s_out.json" % mode)
if os.path.exists(OUT): os.remove(OUT)
GS = unreal.GameplayStatics
W = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
pawn = GS.get_player_character(W, 0); cmc = pawn.get_movement_component()
acts = GS.get_all_actors_of_class(W, unreal.Actor)
sub = None
for s in unreal.ObjectIterator(unreal.EnhancedInputLocalPlayerSubsystem): sub = s
MOVE = unreal.load_asset("/Game/LightAwakens/Input/IA_LA_Move")
S = {"t": time.time(), "step": 0, "h": None, "log": [], "R": {"world": W.get_path_name()}}
def lab(n): return [a for a in acts if a.get_actor_label() == n][0]
def done():
    unreal.unregister_slate_post_tick_callback(S["h"]); S["R"]["log"] = S["log"]
    json.dump(S["R"], open(OUT, "w"), indent=1, default=str)
if mode == "walls":
    wl, wr = lab("Wall_L"), lab("Wall_R")
    def face(w, side):
        b = [c for c in w.get_components_by_class(unreal.BoxComponent)][0]
        return b.get_world_location().x + side * b.get_scaled_box_extent().x
    S["R"]["wall_L_face"] = face(wl, +1); S["R"]["wall_R_face"] = face(wr, -1)
    S["R"]["capsule_radius"] = pawn.get_component_by_class(unreal.CapsuleComponent).get_scaled_capsule_radius()
    S["ext"] = {"minx": 1e9, "maxx": -1e9, "minz": 1e9}
    def tick(dt):
        try:
            el = time.time() - S["t"]; l = pawn.get_actor_location()
            if S["step"] == 0:
                pawn.set_actor_location(unreal.Vector(S["R"]["wall_L_face"] + 120, 0, 140), False, True); cmc.stop_movement_immediately()
                S["step"] = 1; S["t"] = time.time()
            elif S["step"] == 1:
                if el > 0.4: sub.inject_input_vector_for_action(MOVE, unreal.Vector(-1, 0, 0), [], []); S["ext"]["minx"] = min(S["ext"]["minx"], l.x); S["ext"]["minz"] = min(S["ext"]["minz"], l.z)
                if el > 1.9: S["R"]["left_min_x"] = round(S["ext"]["minx"], 2); S["step"] = 2; S["t"] = time.time()
            elif S["step"] == 2:
                pawn.set_actor_location(unreal.Vector(S["R"]["wall_R_face"] - 120, 0, 140), False, True); cmc.stop_movement_immediately()
                S["step"] = 3; S["t"] = time.time()
            elif S["step"] == 3:
                if el > 0.4: sub.inject_input_vector_for_action(MOVE, unreal.Vector(1, 0, 0), [], []); S["ext"]["maxx"] = max(S["ext"]["maxx"], l.x); S["ext"]["minz"] = min(S["ext"]["minz"], l.z)
                if el > 1.9:
                    S["R"]["right_max_x"] = round(S["ext"]["maxx"], 2); S["R"]["min_pawn_z"] = round(S["ext"]["minz"], 2)
                    S["R"]["left_gap_to_face"] = round(S["R"]["left_min_x"] - S["R"]["wall_L_face"], 2)
                    S["R"]["right_gap_to_face"] = round(S["R"]["wall_R_face"] - S["R"]["right_max_x"], 2)
                    done()
        except Exception:
            import traceback; S["log"].append(traceback.format_exc()); done()
elif mode == "moving":
    mp = lab("MovingPlatform_1")
    box = [c for c in mp.get_components_by_class(unreal.BoxComponent)][0]
    hd = [c for c in mp.get_components_by_class(unreal.PaperSpriteComponent) if c.get_name() == "HDVisual"][0]
    S["s"] = {"n": 0, "maxdx": 0.0, "maxdz": 0.0, "minx": 1e9, "maxx": -1e9, "maxy_dev": 0.0}
    def tick(dt):
        try:
            el = time.time() - S["t"]; s = S["s"]
            b = box.get_world_location(); v = hd.get_world_location()
            s["n"] += 1; s["maxdx"] = max(s["maxdx"], abs(v.x - b.x)); s["maxdz"] = max(s["maxdz"], abs(v.z - b.z))
            s["minx"] = min(s["minx"], b.x); s["maxx"] = max(s["maxx"], b.x)
            if el > 6.0:
                S["R"].update({"samples": s["n"], "max_abs_dx_visual_vs_box": round(s["maxdx"], 4), "max_abs_dz_visual_vs_box": round(s["maxdz"], 4),
                               "box_x_min": round(s["minx"], 2), "box_x_max": round(s["maxx"], 2), "range": round(s["maxx"] - s["minx"], 2),
                               "MoveDistance": mp.get_editor_property("MoveDistance"), "MovePeriod": mp.get_editor_property("MovePeriod"),
                               "hd_visible": hd.is_visible(), "hd_world_scale": [round(hd.get_world_scale().x, 4), round(hd.get_world_scale().z, 4)],
                               "box_extent": [box.get_scaled_box_extent().x, box.get_scaled_box_extent().z]})
                done()
        except Exception:
            import traceback; S["log"].append(traceback.format_exc()); done()
S["h"] = unreal.register_slate_post_tick_callback(tick)
