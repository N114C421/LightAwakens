# Stage 4B PIE helper (run DURING PIE).
#   py la_4b_props.py probe                -> dump every prop sprite component (sprite, visible, world pos, sort priority)
#   py la_4b_props.py light <LanternLabel> -> real gameplay: collect the nearest seed, walk to the lantern, inject Interact
#   py la_4b_props.py checkpoint           -> real gameplay: put the player inside the checkpoint trigger
#   py la_4b_props.py complete <x> <z>     -> real gameplay: touch every remaining seed, Interact at every unlit lantern
#                                             (mission done -> gate opens), then park the player at x,z WITHOUT entering the exit
# Output: FinalArt/_Reports/props_<mode>_out.json
import unreal, os, sys, time, json
args = [a for a in sys.argv[1:] if not a.endswith(".py")]
mode = args[0] if args else "probe"
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "_Reports", "props_%s_out.json" % mode)
GS = unreal.GameplayStatics
W = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
pawn = GS.get_player_character(W, 0); cmc = pawn.get_movement_component()
acts = GS.get_all_actors_of_class(W, unreal.Actor)
def by_cls(n): return [a for a in acts if a.get_class().get_name() == n]
mgr = by_cls("BP_LA_MissionManager_C")[0]
sub = None
for s in unreal.ObjectIterator(unreal.EnhancedInputLocalPlayerSubsystem): sub = s
INTERACT = unreal.load_asset("/Game/LightAwakens/Input/IA_LA_Interact")
def con(c): unreal.SystemLibrary.execute_console_command(W, c)
def comp_rows(a):
    rows = []
    for c in a.get_components_by_class(unreal.PrimitiveComponent):
        if isinstance(c, unreal.PaperSpriteComponent):
            s = c.get_sprite(); spr = s.get_name() if s else None
        elif isinstance(c, unreal.PaperGroupedSpriteComponent):
            spr = "grouped x%d" % c.get_instance_count()
        elif isinstance(c, unreal.PaperFlipbookComponent):
            f = c.get_flipbook(); spr = f.get_name() if f else None
        else:
            continue
        l = c.get_world_location()
        rows.append({"comp": c.get_name(), "sprite": spr, "visible": c.is_visible(), "world": [round(l.x, 1), round(l.y, 1), round(l.z, 1)],
                     "scale": [round(c.get_world_scale().x, 3), round(c.get_world_scale().z, 3)], "prio": c.get_editor_property("translucency_sort_priority")})
    return rows
def probe():
    R = {"world": W.get_path_name(), "state": {k: mgr.get_editor_property(k) for k in ("TotalCollectedSeeds", "CurrentSeeds", "LitLanternCount", "DeathCount", "bLevelComplete")}, "actors": []}
    for a in sorted(acts, key=lambda x: x.get_actor_location().x):
        n = a.get_class().get_name()
        if n in ("BP_LA_FireSeed_C", "BP_LA_Lantern_C", "BP_LA_Checkpoint_C", "BP_LA_Goal_C", "BP_LA_DeathZone_C", "BP_LA_Player_C"):
            R["actors"].append({"label": a.get_actor_label(), "class": n, "loc": [round(a.get_actor_location().x, 1), round(a.get_actor_location().z, 1)], "comps": comp_rows(a)})
    return R
if os.path.exists(OUT): os.remove(OUT)
if mode == "probe":
    json.dump(probe(), open(OUT, "w"), indent=1, default=str)
elif mode in ("light", "checkpoint", "complete"):
    con("slomo 1")
    S = {"t": time.time(), "step": 0, "h": None, "log": []}
    lab = args[1] if len(args) > 1 else "Lantern_1"
    def done(extra=None):
        unreal.unregister_slate_post_tick_callback(S["h"])
        R = probe(); R["log"] = S["log"]
        if extra: R.update(extra)
        json.dump(R, open(OUT, "w"), indent=1, default=str)
    def tick(dt):
        try:
            el = time.time() - S["t"]
            if mode == "light":
                lan = [a for a in by_cls("BP_LA_Lantern_C") if a.get_actor_label() == lab][0]
                if S["step"] == 0:
                    if mgr.get_editor_property("CurrentSeeds") < 1:
                        seeds = [a for a in by_cls("BP_LA_FireSeed_C") if not a.is_actor_being_destroyed()]
                        sd = min(seeds, key=lambda a: abs(a.get_actor_location().x - lan.get_actor_location().x))
                        pawn.set_actor_location(sd.get_actor_location(), False, True); S["log"].append("teleport to seed %s" % sd.get_actor_label())
                    S["step"] = 1; S["t"] = time.time()
                elif S["step"] == 1 and el > 0.6:
                    l = lan.get_actor_location(); pawn.set_actor_location(unreal.Vector(l.x - 70, 0, l.z + 40), False, True); cmc.stop_movement_immediately()
                    S["log"].append("seeds=%d, teleport next to %s" % (mgr.get_editor_property("CurrentSeeds"), lab)); S["step"] = 2; S["t"] = time.time()
                elif S["step"] == 2 and el > 0.6:
                    sub.inject_input_vector_for_action(INTERACT, unreal.Vector(1, 0, 0), [], []); S["step"] = 3; S["t"] = time.time()
                elif S["step"] == 3 and el > 0.5:
                    done({"lit": lan.get_editor_property("bLit")})
            elif mode == "checkpoint":
                cp = by_cls("BP_LA_Checkpoint_C")[0]
                if S["step"] == 0:
                    l = cp.get_actor_location(); pawn.set_actor_location(unreal.Vector(l.x + 30, 0, l.z), False, True); cmc.stop_movement_immediately()
                    S["step"] = 1; S["t"] = time.time()
                elif S["step"] == 1 and el > 0.6:
                    l = cp.get_actor_location(); pawn.set_actor_location(unreal.Vector(l.x + 140, 0, l.z), False, True); cmc.stop_movement_immediately()
                    S["step"] = 2; S["t"] = time.time()
                elif S["step"] == 2 and el > 1.0:
                    done({"activated": cp.get_editor_property("bActivated")})
            elif mode == "complete":
                if S["step"] == 0:
                    Q = []
                    for sd in sorted([a for a in by_cls("BP_LA_FireSeed_C") if not a.is_actor_being_destroyed()], key=lambda a: a.get_actor_location().x):
                        Q.append(("seed", sd))
                    for ln in sorted([a for a in by_cls("BP_LA_Lantern_C") if not a.get_editor_property("bLit")], key=lambda a: a.get_actor_location().x):
                        Q.append(("lantern", ln))
                    S["Q"] = Q; S["step"] = 1; S["t"] = time.time() - 1
                elif S["step"] == 1 and el > 0.6:
                    if S["Q"]:
                        kind, a = S["Q"].pop(0); l = a.get_actor_location()
                        if kind == "seed":
                            pawn.set_actor_location(l, False, True); S["log"].append("seed " + a.get_actor_label())
                        else:
                            pawn.set_actor_location(unreal.Vector(l.x - 70, 0, l.z + 40), False, True); cmc.stop_movement_immediately()
                            S["pending"] = a; S["step"] = 2
                        S["t"] = time.time()
                    else:
                        pawn.set_actor_location(unreal.Vector(float(args[1]), 0, float(args[2])), False, True); cmc.stop_movement_immediately()
                        S["step"] = 3; S["t"] = time.time()
                elif S["step"] == 2 and el > 0.6:
                    sub.inject_input_vector_for_action(INTERACT, unreal.Vector(1, 0, 0), [], [])
                    S["log"].append("interact " + S["pending"].get_actor_label()); S["step"] = 1; S["t"] = time.time()
                elif S["step"] == 3 and el > 1.0:
                    done({"gate_open": by_cls("BP_LA_Goal_C")[0].get_editor_property("bOpen")})
                if S["step"] != 3 and el > 60: done({"timeout": True})
        except Exception:
            import traceback; S["log"].append(traceback.format_exc()); done()
    S["h"] = unreal.register_slate_post_tick_callback(tick)
