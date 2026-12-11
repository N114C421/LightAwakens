# Stage 4D PIE parallax motion test (L_Forest PIE, real injected Move/Jump input + two teleports).
# Records camera (pawn CameraComponent) and the three layer world positions every frame, then fits
#   layer_delta = slope * camera_delta   per axis  (expected world slope 1 - p; on-screen scroll ratio = 1 - slope = p)
# Phases: settle, run right, run left, jump x2, fast camera move (teleport +1800 X), deep-pit death + respawn.
# Output: FinalArt/_Reports/parallax_test4d_out.json
import unreal, os, time, json, sys
# optional args (Stage 4E reuse): tp=<x> pit=<x> out=<file name>   defaults = L_Forest values
ARG = dict(a.split("=", 1) for a in sys.argv[1:] if "=" in a)
TP_X = float(ARG.get("tp", 1700)); PIT_X = float(ARG.get("pit", 2464))
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "_Reports", ARG.get("out", "parallax_test4d_out.json"))
if os.path.exists(OUT): os.remove(OUT)
GS = unreal.GameplayStatics
W = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
pawn = GS.get_player_character(W, 0); cmc = pawn.get_movement_component()
CM = GS.get_player_camera_manager(W, 0)   # rendered camera (POV of the pawn SideCamera)
par = [a for a in GS.get_all_actors_of_class(W, unreal.Actor) if a.get_class().get_name() == "BP_LA_ParallaxBackground_C"][0]
comps = {c.get_name()[:-5]: c for c in par.get_components_by_class(unreal.PaperGroupedSpriteComponent)}
sub = None
for s in unreal.ObjectIterator(unreal.EnhancedInputLocalPlayerSubsystem): sub = s
MOVE = unreal.load_asset("/Game/LightAwakens/Input/IA_LA_Move"); JUMP = unreal.load_asset("/Game/LightAwakens/Input/IA_LA_Jump")
mm = [a for a in GS.get_all_actors_of_class(W, unreal.Actor) if a.get_class().get_name() == "BP_LA_MissionManager_C"]
PH = [("settle", 1.0), ("right", 1.5), ("left", 1.2), ("jump", 2.2), ("teleport", 2.5), ("pit", 4.5)]
S = {"i": 0, "t": time.time(), "h": None, "samples": [], "phase_info": {}, "jumps": 0}
def snap(phase):
    c = CM.get_camera_location(); l = pawn.get_actor_location()
    row = {"ph": phase, "cx": c.x, "cz": c.z, "px": l.x, "pz": l.z}
    for L, comp in comps.items():
        w = comp.get_world_location(); row[L + "x"] = w.x; row[L + "z"] = w.z; row[L + "y"] = w.y
    S["samples"].append(row)
def fit(xs, ys):
    n = len(xs); mx = sum(xs) / n; my = sum(ys) / n
    sxx = sum((x - mx) ** 2 for x in xs)
    return (sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sxx) if sxx > 1e-6 else None
def finish():
    unreal.unregister_slate_post_tick_callback(S["h"])
    sm = S["samples"]; c0 = sm[0]
    R = {"samples": len(sm), "init_camera_actor_var": str(par.get_editor_property("InitCamera")), "phase_info": S["phase_info"], "layers": {}}
    for L in ("Far", "Mid", "Near"):
        p = par.get_editor_property(L + "Ratio")
        dcx = [s["cx"] - c0["cx"] for s in sm]; dlx = [s[L + "x"] - c0[L + "x"] for s in sm]
        dcz = [s["cz"] - c0["cz"] for s in sm]; dlz = [s[L + "z"] - c0[L + "z"] for s in sm]
        sx, sz = fit(dcx, dlx), fit(dcz, dlz)
        resid = max(abs(dl - dc * (1 - p)) for dc, dl in zip(dcx, dlx))
        residz = max(abs(dl - dc * (1 - p)) for dc, dl in zip(dcz, dlz))
        ydev = max(abs(s[L + "y"] - c0[L + "y"]) for s in sm)
        # per-phase movement table
        ph = {}
        for name in [n for n, _ in PH]:
            rows = [s for s in sm if s["ph"] == name]
            if len(rows) < 2: continue
            a, b = rows[0], rows[-1]
            dc = b["cx"] - a["cx"]; dl = b[L + "x"] - a[L + "x"]; dcz_ = b["cz"] - a["cz"]; dlz_ = b[L + "z"] - a[L + "z"]
            ph[name] = {"cam_dx": round(dc, 1), "layer_dx": round(dl, 2), "screen_scroll_x_ratio": round(1 - dl / dc, 4) if abs(dc) > 1 else None,
                        "cam_dz": round(dcz_, 1), "layer_dz": round(dlz_, 2), "screen_scroll_z_ratio": round(1 - dlz_ / dcz_, 4) if abs(dcz_) > 1 else None}
        R["layers"][L] = {"p": p, "world_slope_x": round(sx, 5) if sx is not None else None, "world_slope_z": round(sz, 5) if sz is not None else None,
                          "screen_ratio_x": round(1 - sx, 5) if sx is not None else None, "screen_ratio_z": round(1 - sz, 5) if sz is not None else None,
                          "max_residual_x": round(resid, 4), "max_residual_z": round(residz, 4), "max_y_change": round(ydev, 4), "phases": ph}
    R["cam_range_x"] = [round(min(s["cx"] for s in sm), 1), round(max(s["cx"] for s in sm), 1)]
    R["cam_range_z"] = [round(min(s["cz"] for s in sm), 1), round(max(s["cz"] for s in sm), 1)]
    if mm: R["deaths_after"] = mm[0].get_editor_property("DeathCount")
    json.dump(R, open(OUT, "w"), indent=1, default=str)
def tick(dt):
    try:
        name, dur = PH[S["i"]]; el = time.time() - S["t"]
        if el == 0 or name not in S["phase_info"]:
            l = pawn.get_actor_location(); S["phase_info"][name] = {"start_pawn": [round(l.x), round(l.z)]}
            if name == "settle":
                pawn.set_actor_location(unreal.Vector(-300, 0, 140), False, True); cmc.stop_movement_immediately()
            if name == "teleport":
                pawn.set_actor_location(unreal.Vector(TP_X, 0, 140), False, True); cmc.stop_movement_immediately()
            if name == "pit":
                pawn.set_actor_location(unreal.Vector(PIT_X, 0, 120), False, True); cmc.stop_movement_immediately()
        if name == "right": sub.inject_input_vector_for_action(MOVE, unreal.Vector(1, 0, 0), [], [])
        if name == "left": sub.inject_input_vector_for_action(MOVE, unreal.Vector(-1, 0, 0), [], [])
        if name == "jump" and ((el > 0.05 and S["jumps"] == 0) or (el > 1.1 and S["jumps"] == 1)):
            sub.inject_input_vector_for_action(JUMP, unreal.Vector(1, 0, 0), [], []); S["jumps"] += 1
        snap(name)
        if el > dur:
            l = pawn.get_actor_location(); S["phase_info"][name]["end_pawn"] = [round(l.x), round(l.z)]
            S["i"] += 1; S["t"] = time.time()
            if S["i"] >= len(PH): finish()
    except Exception:
        import traceback; json.dump({"error": traceback.format_exc()}, open(OUT, "w")); unreal.unregister_slate_post_tick_callback(S["h"])
S["h"] = unreal.register_slate_post_tick_callback(tick)
