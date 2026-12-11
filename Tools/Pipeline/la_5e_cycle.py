# Stage 5E version of la_5d_cycle.py (editor-side test tool). The old cycle went back to the menu through the pause
# menu (Esc -> 返回主選單), which no longer exists. New loop, N times:
#   L_MainMenu -> click 開始遊戲 -> L_Forest -> inject Esc (IA_LA_Pause) x3 -> verify NOT paused, no WBP_LA_Pause, cursor off
#   -> R (IA_LA_Restart) -> L_Forest reloaded -> PC.LA_GoMainMenu (the function the result screen's 返回主選單 button runs)
#   -> L_MainMenu
# On every world arrival it records widget instance counts (5 LA classes), pause state, cursor and pawn.
#   py la_5e_cycle.py <N>   -> FinalArt/_Reports/ui5e_cycle.json
import unreal, os, sys, json, time
N = int([a for a in sys.argv[1:] if not a.endswith(".py")][-1])
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "_Reports", "ui5e_cycle.json")
GS = unreal.GameplayStatics
UES = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
UI = "/Game/LightAwakens/UI/"
NAMES = ["WBP_LA_MainMenu", "WBP_LA_Instructions", "WBP_LA_HUD", "WBP_LA_Pause", "WBP_LA_Result"]
CLS = {n: unreal.load_class(None, UI + n + "." + n + "_C") for n in NAMES}
PAUSE = unreal.load_asset("/Game/LightAwakens/Input/IA_LA_Pause")
RESTART = unreal.load_asset("/Game/LightAwakens/Input/IA_LA_Restart")
S = {"world": None, "arrive": 0, "step": 0, "cycles": 0, "forest_visits": 0, "log": [], "esc_checks": [], "t0": time.time()}
def counts(W):
    c = {n: [0, 0, 0] for n in NAMES}   # [in this world, in viewport, in any other world (leftovers)]
    for w in unreal.ObjectIterator(unreal.UserWidget):
        if w.get_name().startswith("Default__"): continue
        for n, k in CLS.items():
            if w.get_class() == k:
                if w.get_world() == W:
                    c[n][0] += 1; c[n][1] += 1 if w.is_in_viewport() else 0
                elif w.get_world() is not None:
                    c[n][2] += 1
    return c
def sub(W):
    for s in unreal.ObjectIterator(unreal.EnhancedInputLocalPlayerSubsystem):
        if s.get_world() == W: return s
def finish():
    unreal.unregister_slate_post_tick_callback(S["h"])
    L = S["log"]
    S["summary"] = {"arrivals": len(L), "cycles": S["cycles"],
                    "max_in_world": {n: max(e["w"][n][0] for e in L) for n in NAMES},
                    "max_in_viewport": {n: max(e["w"][n][1] for e in L) for n in NAMES},
                    "leftovers_other_worlds_max": {n: max(e["w"][n][2] for e in L) for n in NAMES},
                    "any_paused_on_arrival": any(e["paused"] for e in L),
                    "menu_cursor_all": all(e["cursor"] for e in L if "MainMenu" in e["world"]),
                    "game_cursor_none": not any(e["cursor"] for e in L if "Forest" in e["world"]),
                    "menu_has_pawn": any(e["pawn"] for e in L if "MainMenu" in e["world"]),
                    "esc_checks": len(S["esc_checks"]),
                    "esc_never_paused": all(not e["paused"] and e["pause_widgets"] == 0 and not e["cursor"] for e in S["esc_checks"])}
    json.dump(S, open(OUT, "w"), indent=1, default=str)
def tick(dt):
    try:
        W = UES.get_game_world()
        if W is None: return
        if W != S["world"]:
            S["world"] = W; S["arrive"] = time.time(); S["step"] = 0; S["logged"] = False
            return
        el = time.time() - S["arrive"]
        if el < 1.0: return
        pc = GS.get_player_controller(W, 0)
        if not S["logged"]:
            S["log"].append({"world": W.get_name(), "w": counts(W), "paused": GS.is_game_paused(W),
                             "cursor": pc.get_editor_property("show_mouse_cursor") if pc else None,
                             "pawn": GS.get_player_pawn(W, 0) is not None, "game_time": round(GS.get_time_seconds(W), 2)})
            S["logged"] = True
            if "Forest" in W.get_name(): S["forest_visits"] += 1
        if "MainMenu" in W.get_name():
            if S["cycles"] >= N: finish(); return
            if S["step"] == 0:
                ws = [w for w in unreal.ObjectIterator(unreal.UserWidget) if w.get_class() == CLS["WBP_LA_MainMenu"] and w.get_world() == W and w.is_in_viewport()]
                if ws: ws[0].get_editor_property("BtnStart").on_clicked.broadcast(); S["step"] = 1
        elif "Forest" in W.get_name():
            if S["step"] == 0:
                s = sub(W)
                for _ in range(3): s.inject_input_vector_for_action(PAUSE, unreal.Vector(1, 0, 0), [], [])
                S["step"] = 1; S["tp"] = time.time()
            elif S["step"] == 1 and time.time() - S["tp"] > 0.5:
                pw = sum(1 for w in unreal.ObjectIterator(unreal.UserWidget) if w.get_class() == CLS["WBP_LA_Pause"] and not w.get_name().startswith("Default__"))
                S["esc_checks"].append({"visit": S["forest_visits"], "paused": GS.is_game_paused(W), "pause_widgets": pw,
                                        "cursor": pc.get_editor_property("show_mouse_cursor"), "bPaused": pc.get_editor_property("bPaused")})
                if S["forest_visits"] % 2 == 1:      # first visit of this cycle: restart with R
                    sub(W).inject_input_vector_for_action(RESTART, unreal.Vector(1, 0, 0), [], [])
                else:                                 # after the R reload: back to the menu
                    pc.call_method("LA_GoMainMenu"); S["cycles"] += 1
                S["step"] = 2
        if time.time() - S["t0"] > 240: S["timeout"] = True; finish()
    except Exception as e:
        import traceback; S["err"] = traceback.format_exc(); finish()
S["h"] = unreal.register_slate_post_tick_callback(tick)
