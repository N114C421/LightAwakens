# Stage 5E PIE helper (editor-side test tool only): fire the old pause action IA_LA_Pause every <period> s for <dur> s
# (also across level loads and while the result screen is up) and record what each press changed.
#   py la_5e_escspam.py <tag> <dur> <period>   -> FinalArt/_Reports/escspam5e_<tag>.json
# Per press it logs: world, game paused, WBP_LA_Pause instances (excl. CDO), cursor, PC.bPaused, result screen up,
# RemainingTime and the same values ~0.25 s later (so a delayed reaction would be caught too).
import unreal, os, sys, json, time
a = [x for x in sys.argv[1:] if not x.endswith(".py")]
TAG = a[0] if a else "x"; DUR = float(a[1]) if len(a) > 1 else 60; PER = float(a[2]) if len(a) > 2 else 1.0
OUT = "C:/Users/USER/Downloads/LightAwakens/FinalArt/_Reports/escspam5e_%s.json" % TAG
if os.path.exists(OUT): os.remove(OUT)
GS = unreal.GameplayStatics; UES = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
IA = unreal.load_asset("/Game/LightAwakens/Input/IA_LA_Pause")
PCLS = unreal.load_class(None, "/Game/LightAwakens/UI/WBP_LA_Pause.WBP_LA_Pause_C")
RCLS = unreal.load_class(None, "/Game/LightAwakens/UI/WBP_LA_Result.WBP_LA_Result_C")
S = {"t0": time.time(), "last": 0, "presses": [], "pending": []}
def state(W):
    pc = GS.get_player_controller(W, 0)
    m = [x for x in GS.get_all_actors_of_class(W, unreal.Actor) if x.get_class().get_name() == "BP_LA_MissionManager_C"]
    d = {"world": W.get_name(), "gt": round(GS.get_time_seconds(W), 2), "paused": GS.is_game_paused(W),
         "pause_w": sum(1 for w in unreal.ObjectIterator(unreal.UserWidget) if w.get_class() == PCLS and not w.get_name().startswith("Default__")),
         "result": sum(1 for w in unreal.ObjectIterator(unreal.UserWidget) if w.get_class() == RCLS and w.get_world() == W and w.is_in_viewport()),
         "cursor": pc.get_editor_property("show_mouse_cursor") if pc else None}
    try: d["bPaused"] = pc.get_editor_property("bPaused")
    except Exception: d["bPaused"] = None
    if m: d["time"] = round(m[0].get_editor_property("RemainingTime"), 2)
    return d
def finish():
    unreal.unregister_slate_post_tick_callback(S["h"])
    P = S["presses"]
    S["summary"] = {"presses": len(P), "during_result": sum(1 for p in P if p["before"]["result"]),
                    "any_paused": any(p["before"]["paused"] or p.get("after", {}).get("paused") for p in P),
                    "any_pause_widget": any(p["before"]["pause_w"] or p.get("after", {}).get("pause_w") for p in P),
                    "any_bPaused": any(p["before"]["bPaused"] or p.get("after", {}).get("bPaused") for p in P),
                    "cursor_changed_by_press": [i for i, p in enumerate(P) if "after" in p and p["after"]["world"] == p["before"]["world"]
                                                and p["after"]["cursor"] != p["before"]["cursor"] and p["after"]["result"] == p["before"]["result"]],
                    "result_closed_by_press": [i for i, p in enumerate(P) if "after" in p and p["before"]["result"] and not p["after"]["result"]
                                               and p["after"]["world"] == p["before"]["world"]],
                    "timer_stalled_by_press": [i for i, p in enumerate(P) if "after" in p and "time" in p["before"] and p["after"]["world"] == p["before"]["world"]
                                               and not p["before"]["result"] and p["before"]["time"] > 0.5 and p["after"]["time"] >= p["before"]["time"]]}
    json.dump({k: v for k, v in S.items() if k not in ("h", "pending")}, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
def tick(dt):
    try:
        now = time.time() - S["t0"]; W = UES.get_game_world()
        if W is None: finish(); return
        for p in list(S["pending"]):
            if now - p["t"] >= 0.25:
                p["after"] = state(W); S["pending"].remove(p)
        if now - S["last"] >= PER:
            S["last"] = now
            sub = None
            for x in unreal.ObjectIterator(unreal.EnhancedInputLocalPlayerSubsystem):
                if x.get_world() == W: sub = x
            if sub:
                b = state(W); sub.inject_input_vector_for_action(IA, unreal.Vector(1, 0, 0), [], [])
                rec = {"t": round(now, 2), "before": b}; S["presses"].append(rec); S["pending"].append(rec)
        if now > DUR: finish()
    except Exception:
        import traceback; S["err"] = traceback.format_exc()[-800:]; finish()
S["h"] = unreal.register_slate_post_tick_callback(tick)
