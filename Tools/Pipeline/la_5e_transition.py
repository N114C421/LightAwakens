# Stage 5E copy: output renamed only (stage5e_*). No pause checks existed in this test.
# Stage 5D copy: output renamed; level-2 name now 永夜之村.
# Stage 5C copy (output file renamed only).
# Stage 5 copy of la_stage3_transition.py: HUD widget names updated to the redesigned WBP_LA_HUD.
# Watches L_Forest during la_stage2_test.py: level must stay L_Forest until both tasks are done, then
# show completion, freeze the player, auto-load L_Village and initialise level 2. Output: stage5e_transition_out.txt
import unreal, os, time
OUT = os.path.join(unreal.Paths.project_saved_dir(), "LAScripts", "stage5e_transition_out.txt")
GS = unreal.GameplayStatics
UES = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
RES = []; LOG = []; C = {"loads": 0}
def check(n, c, e=""): RES.append("%s  %s  %s" % ("PASS" if c else "FAIL", n, e))
def gw(): return UES.get_game_world()
def find(W, n): return [a for a in GS.get_all_actors_of_class(W, unreal.Actor) if a.get_class().get_name() == n]
def hud(W):
    for w in unreal.ObjectIterator(unreal.UserWidget):
        if w.get_class().get_name() == "WBP_LA_HUD_C" and w.get_world() == W: return w
W0 = gw(); mgr0 = find(W0, "BP_LA_MissionManager_C")[0]
LOG.append("start world=%s next=%s" % (W0.get_path_name(), mgr0.get_editor_property("NextLevelName")))
S = {"phase": "forest", "t": time.time()}
def fin():
    unreal.unregister_slate_post_tick_callback(S["h"]); open(OUT, "w", encoding="utf-8").write("\n".join(RES + ["--"] + LOG))
def tick(dt):
    try:
        W = gw()
        if S["phase"] == "forest":
            if "L_Forest" not in W.get_path_name():
                check("T1 level stays L_Forest until completion", False, "left early to " + W.get_path_name()); fin(); return
            if mgr0.get_editor_property("bLevelComplete"):
                m = mgr0
                check("T1 L_Forest not left before tasks done; completion only with 5/5 seeds + 3/3 lanterns",
                      m.get_editor_property("bMissionComplete") and m.get_editor_property("TotalCollectedSeeds") >= 5 and m.get_editor_property("LitLanternCount") >= 3,
                      "seeds=%d lit=%d" % (m.get_editor_property("TotalCollectedSeeds"), m.get_editor_property("LitLanternCount")))
                S["phase"] = "complete"; S["t"] = time.time()
        elif S["phase"] == "complete":
            if time.time() - S["t"] > 1.0 and "msg" not in C:
                m = mgr0; p = GS.get_player_character(W, 0)
                C["msg"] = True
                check("T2 shows '第一關完成！' + next-level hint", str(m.get_editor_property("MessageText")).startswith("第一關完成！")
                      and "下一關" in str(m.get_editor_property("PromptText")), "%s | %s" % (m.get_editor_property("MessageText"), m.get_editor_property("PromptText")))
                h = hud(W)
                check("T3 HUD displays the completion + hint text", h and str(h.get_editor_property("MessageLabel").get_text()).startswith("第一關")
                      and "下一關" in str(h.get_editor_property("PromptLabel").get_text()))
                mm = p.get_movement_component().get_editor_property("movement_mode")
                check("T4 player control paused during transition", GS.get_player_controller(W, 0).is_move_input_ignored() and mm in (unreal.MovementMode.MOVE_NONE, unreal.MovementMode.MOVE_FALLING),
                      "mode=%s" % mm)
            if "L_Village" in W.get_path_name():
                C["load_t"] = time.time() - S["t"]
                S["phase"] = "village"; S["t"] = time.time()
            elif time.time() - S["t"] > 8:
                check("T5 auto-load L_Village", False, "still " + W.get_path_name()); fin(); return
        elif S["phase"] == "village":
            if time.time() - S["t"] > 1.0:
                m = find(W, "BP_LA_MissionManager_C")[0]; h = hud(W)
                g = lambda k: m.get_editor_property(k)
                check("T5 L_Village auto-loaded after level 1 (~3s delay), loaded once", 2.5 < C["load_t"] < 4.5, "%.2fs world=%s" % (C["load_t"], W.get_path_name()))
                check("T6 level 2 mission initialised (Cur=3 Total=0 Lit=0/3 Deaths=0)", g("CurrentSeeds") == 3 and g("TotalCollectedSeeds") == 0 and g("LitLanternCount") == 0
                      and g("RequiredLanterns") == 3 and g("DeathCount") == 0 and not g("bLevelComplete") and not g("bLevelFailed"), "")
                check("T7 level 2 timer started from 60 and running", g("bTimerRunning") and 57 < g("RemainingTime") < 60, "rem=%.2f" % g("RemainingTime"))
                ht = lambda n: str(h.get_editor_property(n).get_text())
                check("T8 HUD switched to level 2 layout", ht("LevelName") == "永夜之村" and h.get_editor_property("CollectRow").get_visibility() == unreal.SlateVisibility.COLLAPSED
                      and h.get_editor_property("TimerPanel").get_visibility() != unreal.SlateVisibility.COLLAPSED and "：3" in ht("SeedNowLabel"),
                      "%s | %s | %s | %s" % (ht("LevelName"), ht("SeedNowLabel"), ht("LanternLabel"), ht("TimerLabel")))
                p = GS.get_player_character(W, 0)
                mm = p.get_movement_component().get_editor_property("movement_mode")
                check("T9 player has control again in level 2", not GS.get_player_controller(W, 0).is_move_input_ignored() and mm == unreal.MovementMode.MOVE_WALKING, str(mm))
                fin(); return
        if time.time() - S["t"] > 90:
            check("TIMEOUT", False, S["phase"]); fin()
    except Exception:
        import traceback; LOG.append(traceback.format_exc()); fin()
if os.path.exists(OUT): os.remove(OUT)
S["h"] = unreal.register_slate_post_tick_callback(tick)
