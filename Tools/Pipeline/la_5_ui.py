# Stage 5 PIE UI test harness (run DURING PIE, editor-side test tool only - not a game runtime dependency).
#   py la_5_ui.py state <tag>                 -> dump world, widgets (count / in viewport), cursor, pause, manager, HUD texts
#   py la_5_ui.py click <WBP_Name> <Button>   -> broadcast the button's OnClicked (same handler a mouse click runs)
#   py la_5_ui.py esc                         -> inject IA_LA_Pause for one frame (real Enhanced Input path, Esc mapping)
#   py la_5_ui.py key <IA_Name>               -> inject any IA_LA_* bool action for one frame (e.g. IA_LA_Restart)
#   py la_5_ui.py settime <seconds>           -> TEST SHORTCUT: set level-2 RemainingTime (used only to reach failure fast)
# Output: FinalArt/_Reports/ui5_<mode>_<tag>.json
import unreal, os, sys, json, time
args = [a for a in sys.argv[1:] if not a.endswith(".py")]
mode = args[0] if args else "state"
tag = args[-1] if len(args) > 1 else "x"
REP = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "_Reports")
OUT = os.path.join(REP, "ui5_%s_%s.json" % (mode, tag))
GS = unreal.GameplayStatics
W = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
UI = "/Game/LightAwakens/UI/"
WBPS = ["WBP_LA_MainMenu", "WBP_LA_Instructions", "WBP_LA_HUD", "WBP_LA_Pause", "WBP_LA_Result"]
def wcls(n): return unreal.load_class(None, UI + n + "." + n + "_C")
def widgets(n):
    c = wcls(n)
    return [w for w in unreal.ObjectIterator(unreal.UserWidget) if w.get_class() == c and w.get_world() == W]
def sub():
    s = None
    for x in unreal.ObjectIterator(unreal.EnhancedInputLocalPlayerSubsystem):
        if x.get_world() == W or s is None: s = x
    return s
def txt(w, n):
    try:
        t = w.get_editor_property(n); return {"text": str(t.get_text()), "vis": str(t.get_visibility()).split(".")[-1].rstrip(">").split(":")[0]}
    except Exception as e: return "ERR " + str(e)[:80]
def state():
    R = {"t": time.time(), "world": W.get_path_name() if W else None}
    if not W: return R
    R["paused"] = GS.is_game_paused(W)
    R["game_time"] = round(GS.get_time_seconds(W), 3)
    pc = GS.get_player_controller(W, 0)
    R["pc"] = pc.get_class().get_name() if pc else None
    if pc:
        R["cursor"] = pc.get_editor_property("show_mouse_cursor")
        for k in ("bPaused", "bResultShown"):
            try: R[k] = pc.get_editor_property(k)
            except Exception: pass
    pawn = GS.get_player_pawn(W, 0)
    R["pawn"] = pawn.get_class().get_name() if pawn else None
    if pawn:
        l = pawn.get_actor_location(); R["pawn_loc"] = [round(l.x, 1), round(l.z, 1)]
    R["widgets"] = {}
    for n in WBPS:
        ws = widgets(n)
        R["widgets"][n] = {"count": len(ws), "in_viewport": sum(1 for w in ws if w.is_in_viewport())}
    acts = GS.get_all_actors_of_class(W, unreal.Actor)
    mm = [a for a in acts if a.get_class().get_name() == "BP_LA_MissionManager_C"]
    if mm:
        m = mm[0]
        R["mgr"] = {k: m.get_editor_property(k) for k in ("LevelDisplayName", "TotalCollectedSeeds", "CurrentSeeds", "LitLanternCount", "DeathCount",
                                                          "bLevelComplete", "bLevelFailed", "bUseTimeLimit", "bTimerRunning", "PromptText", "NextLevelName")}
        R["mgr"]["RemainingTime"] = round(m.get_editor_property("RemainingTime"), 3)
    plats = [a for a in acts if a.get_class().get_name() == "BP_LA_MovingPlatform_C"]
    R["platforms"] = [[round(p.get_actor_location().x, 2), round(p.get_actor_location().z, 2)] for p in plats]
    hud = [w for w in widgets("WBP_LA_HUD") if w.is_in_viewport()]
    if hud:
        h = hud[0]
        R["hud_vis"] = str(h.get_visibility())
        R["hud"] = {n: txt(h, n) for n in ("LevelName", "SeedNowLabel", "CollectLabel", "LanternLabel", "DeathLabel", "TimerLabel", "MessageLabel", "PromptLabel")}
        R["hud"]["CollectRow"] = txt(h, "CollectRow") if False else str(h.get_editor_property("CollectRow").get_visibility())
        for p in ("TimerPanel", "MessagePanel", "PromptPanel"):
            R["hud"][p] = str(h.get_editor_property(p).get_visibility())
        try:
            c = h.get_editor_property("TimerLabel").get_editor_property("color_and_opacity").get_editor_property("specified_color")
            R["hud"]["timer_color"] = [round(c.r, 2), round(c.g, 2), round(c.b, 2)]
        except Exception as e: R["hud"]["timer_color"] = str(e)[:80]
    res = [w for w in widgets("WBP_LA_Result") if w.is_in_viewport()]
    if res:
        r = res[0]
        R["result"] = {n: txt(r, n) for n in ("ResultTitle", "ResultSub", "StatLantern", "StatTime", "StatDeath", "BtnPrimaryText")}
        R["result"]["Stat2"] = str(r.get_editor_property("Stat2").get_visibility())
        R["result"]["bVictory"] = r.get_editor_property("bVictory")
    mm_w = [w for w in widgets("WBP_LA_MainMenu") if w.is_in_viewport()]
    if mm_w: R["confirm_panel"] = str(mm_w[0].get_editor_property("ConfirmPanel").get_visibility())
    return R
R = {"mode": mode}
try:
    if mode == "state":
        R.update(state())
    elif mode == "click":
        ws = [w for w in widgets(args[1]) if w.is_in_viewport()]
        R["found"] = len(ws)
        if ws:
            ws[0].get_editor_property(args[2]).on_clicked.broadcast(); R["clicked"] = args[1] + "." + args[2]
        R["after"] = state()
    elif mode in ("esc", "key"):
        ia = unreal.load_asset("/Game/LightAwakens/Input/" + ("IA_LA_Pause" if mode == "esc" else args[1]))
        s = sub()
        st = {"n": 0}
        def tick(dt):
            if st["n"] == 0: s.inject_input_vector_for_action(ia, unreal.Vector(1, 0, 0), [], [])
            st["n"] += 1
            if st["n"] >= 3:
                unreal.unregister_slate_post_tick_callback(st["h"])
                json.dump(dict(R, after=state()), open(OUT, "w"), indent=1, default=str)
        st["h"] = unreal.register_slate_post_tick_callback(tick)
        R["pending"] = True
    elif mode == "lantern":   # PREVIEW SETUP: place the player at the first unlit lantern, then press E once (real input)
        acts = GS.get_all_actors_of_class(W, unreal.Actor)
        lan = sorted([a for a in acts if a.get_class().get_name() == "BP_LA_Lantern_C" and not a.get_editor_property("bLit")], key=lambda a: a.get_actor_location().x)[0]
        pawn = GS.get_player_pawn(W, 0); l = lan.get_actor_location()
        pawn.set_actor_location(unreal.Vector(l.x - 30, 0, l.z + 40), False, True)
        ia = unreal.load_asset("/Game/LightAwakens/Input/IA_LA_Interact"); s = sub(); st = {"n": 0}
        def tick(dt):
            st["n"] += 1
            if st["n"] == 30: s.inject_input_vector_for_action(ia, unreal.Vector(1, 0, 0), [], [])
            if st["n"] >= 40:
                unreal.unregister_slate_post_tick_callback(st["h"]); json.dump(dict(R, after=state()), open(OUT, "w"), indent=1, default=str)
        st["h"] = unreal.register_slate_post_tick_callback(tick); R["pending"] = True
    elif mode == "settime":
        m = [a for a in GS.get_all_actors_of_class(W, unreal.Actor) if a.get_class().get_name() == "BP_LA_MissionManager_C"][0]
        m.set_editor_property("RemainingTime", float(args[1])); R["set"] = float(args[1]); R["after"] = state()
except Exception as e:
    import traceback; R["err"] = traceback.format_exc()
if not R.get("pending"):
    json.dump(R, open(OUT, "w"), indent=1, default=str)
