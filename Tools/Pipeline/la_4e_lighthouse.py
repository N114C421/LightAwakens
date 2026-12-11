# Stage 4E PIE helper (L_Village): lighthouse state readout, optional real "enter" of the open lighthouse.
#   py la_4e_lighthouse.py state <tag>   -> write Door sprite / Glow / bOpen / mission flags to _Reports/lighthouse_<tag>.json
#   py la_4e_lighthouse.py enter <tag>   -> place the player in front of the lighthouse door (x 4330) and inject Move right
#                                           for 1.2 s (real overlap with the Trigger), then write the state as in "state"
import unreal, os, sys, time, json
args = [a for a in sys.argv[1:] if not a.endswith(".py")]
mode = args[0] if args else "state"; tag = args[1] if len(args) > 1 else mode
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "_Reports", "lighthouse_%s.json" % tag)
if os.path.exists(OUT): os.remove(OUT)
GS = unreal.GameplayStatics
W = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
pawn = GS.get_player_character(W, 0)
def find(cn): return [a for a in GS.get_all_actors_of_class(W, unreal.Actor) if a.get_class().get_name() == cn]
def dump(extra=None):
    lh = find("BP_LA_Goal_C")[0]; mm = find("BP_LA_MissionManager_C")[0]
    R = {"world": W.get_name()}
    for c in lh.get_components_by_class(unreal.PrimitiveComponent):
        d = {"visible": c.is_visible(), "collision": str(c.get_collision_enabled())}
        if isinstance(c, unreal.PaperSpriteComponent):
            s = c.get_editor_property("source_sprite"); d["sprite"] = s.get_name() if s else None
            o, e, r = unreal.SystemLibrary.get_component_bounds(c); d["bounds_z"] = [round(o.z - e.z, 2), round(o.z + e.z, 2)]; d["bounds_x"] = [round(o.x - e.x, 2), round(o.x + e.x, 2)]
        R[c.get_name()] = d
    R["bOpen"] = lh.get_editor_property("bOpen")
    for k in ("LitLanternCount", "bMissionComplete", "bLevelComplete", "bLevelFailed", "RemainingTime"):
        try: R[k] = mm.get_editor_property(k)
        except Exception: pass
    l = pawn.get_actor_location(); R["pawn"] = [round(l.x, 1), round(l.z, 1)]
    if extra: R.update(extra)
    json.dump(R, open(OUT, "w"), indent=1, default=str)
if mode == "state":
    dump()
else:
    sub = None
    for s in unreal.ObjectIterator(unreal.EnhancedInputLocalPlayerSubsystem): sub = s
    MOVE = unreal.load_asset("/Game/LightAwakens/Input/IA_LA_Move")
    pawn.set_actor_location(unreal.Vector(4330, 0, 140), False, True); pawn.get_movement_component().stop_movement_immediately()
    S = {"t": time.time(), "h": None}
    def tick(dt):
        try:
            if time.time() - S["t"] < 1.2: sub.inject_input_vector_for_action(MOVE, unreal.Vector(1, 0, 0), [], []); return
            unreal.unregister_slate_post_tick_callback(S["h"]); dump({"entered": True})
        except Exception:
            import traceback; json.dump({"error": traceback.format_exc()}, open(OUT, "w")); unreal.unregister_slate_post_tick_callback(S["h"])
    S["h"] = unreal.register_slate_post_tick_callback(tick)
