# Stage 5E copy: output renamed only (stage5e_*). No pause checks existed in this test.
# Stage 5D copy: output renamed; level-2 name now 永夜之村.
# Stage 6A copy: output renamed; V03 timer expectation fixed (HUD shows RemainingTime rounded UP, e.g. 59.18 s -> "01:00").
# Stage 5C copy (output file renamed only).
# Stage 5 copy of la_stage3_village_test.py: HUD widget names / timer format / gold colour updated to the redesigned WBP_LA_HUD.
# Stage 3 L_Village logic test (run in L_Village PIE). Teleports for setup + real injected E/R input.
# Some timer edge cases shorten RemainingTime directly (noted in results). Output: stage5e_village_test_out.txt
import unreal, os, time, math
OUT = os.path.join(unreal.Paths.project_saved_dir(), "LAScripts", "stage5e_village_test_out.txt")
GS = unreal.GameplayStatics
R = {}
def refs():
    W = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
    R["W"] = W; R["pawn"] = GS.get_player_character(W, 0)
    acts = GS.get_all_actors_of_class(W, unreal.Actor)
    f = lambda n: [a for a in acts if a.get_class().get_name() == n]
    R["mgr"] = f("BP_LA_MissionManager_C")[0]
    R["lan"] = sorted(f("BP_LA_Lantern_C"), key=lambda a: a.get_actor_location().x)
    R["goal"] = f("BP_LA_Goal_C")[0]
    R["hud"] = None
    for w in unreal.ObjectIterator(unreal.UserWidget):
        if w.get_class().get_name() == "WBP_LA_HUD_C" and w.get_world() == W: R["hud"] = w
    for s in unreal.ObjectIterator(unreal.EnhancedInputLocalPlayerSubsystem): R["sub"] = s
refs()
IA = {n: unreal.load_asset("/Game/LightAwakens/Input/" + n) for n in ("IA_LA_Interact", "IA_LA_Restart", "IA_LA_Move")}
RES = []; LOG = []; C = {}
def M(n): return R["mgr"].get_editor_property(n)
def SM(n, v): R["mgr"].set_editor_property(n, v)
def st(): return "Cur=%d Total=%d Lit=%d Deaths=%d Rem=%.2f Run=%s Fail=%s Done=%s Open=%s" % (M("CurrentSeeds"), M("TotalCollectedSeeds"),
    M("LitLanternCount"), M("DeathCount"), M("RemainingTime"), M("bTimerRunning"), M("bLevelFailed"), M("bLevelComplete"), R["goal"].get_editor_property("bOpen"))
def check(n, c, e=""): RES.append("%s  %s  %s" % ("PASS" if c else "FAIL", n, e))
def hud(n): return R["hud"].get_editor_property(n)
def htxt(n): return str(hud(n).get_text())
def mmss(s): return "%02d:%02d" % (s // 60, s % 60)
def exp_timer():     # HUD = ceil(RemainingTime) as mm:ss; allow the value one frame earlier
    r = M("RemainingTime"); return {mmss(math.ceil(r)), mmss(math.ceil(r + 0.05))}
def tp(x, z):
    R["pawn"].set_actor_location(unreal.Vector(x, 0, z), False, True); R["pawn"].get_movement_component().stop_movement_immediately()
def inj(n, v=1.0): R["sub"].inject_input_vector_for_action(IA[n], unreal.Vector(v, 0, 0), [], [])
def pos(): return R["pawn"].get_actor_location()
def s_init():
    check("V01 L_Village initial: Cur=3 Total=0 Req=0/3 Lit=0 Deaths=0", M("CurrentSeeds") == 3 and M("TotalCollectedSeeds") == 0 and M("RequiredSeeds") == 0
          and M("RequiredLanterns") == 3 and M("LitLanternCount") == 0 and M("DeathCount") == 0, st())
    check("V02 timer configured 60s and running after player spawn", M("bUseTimeLimit") and M("TimeLimit") == 60 and M("bTimerRunning") and 55 < M("RemainingTime") <= 60, st())
    check("V03 HUD village layout", htxt("LevelName") == "永夜之村" and hud("CollectRow").get_visibility() == unreal.SlateVisibility.COLLAPSED
          and "：3" in htxt("SeedNowLabel") and "0 / 3" in htxt("LanternLabel") and htxt("TimerLabel") in exp_timer(),
          "%s | %s | %s | %s (expected %s, Rem=%.2f) | seeds=%s" % (htxt("LevelName"), htxt("SeedNowLabel"), htxt("LanternLabel"), htxt("TimerLabel"), "/".join(sorted(exp_timer())), M("RemainingTime"), hud("CollectRow").get_visibility()))
    C["r0"] = M("RemainingTime"); C["t0"] = time.time()
def s_timer():
    d = C["r0"] - M("RemainingTime"); w = time.time() - C["t0"]
    check("V04 countdown decreases in real time", abs(d - w) < 0.15 and d > 0.9, "game %.2fs vs wall %.2fs" % (d, w))
    tp(4230, 100)
def s_walk_goal(): C["walk"] = True
def s_goal_locked():
    C["walk"] = False
    check("V05 lighthouse locked with 0/3 lanterns (blocks, no completion)", not M("bLevelComplete") and not R["goal"].get_editor_property("bOpen") and pos().x < 4380,
          "x=%.0f %s" % (pos().x, st()))
    check("V06 locked hint shows lantern progress", "燈塔尚未亮起" in str(M("MessageText")) and "0/3" in str(M("MessageText")) and "火種" not in str(M("MessageText")), str(M("MessageText")))
    tp(524, 360)
def s_l1(): inj("IA_LA_Interact")
def s_l1c():
    check("V07 light Lantern_1 consumes 1 starting seed (Total stays 0)", M("LitLanternCount") == 1 and M("CurrentSeeds") == 2 and M("TotalCollectedSeeds") == 0, st())
    inj("IA_LA_Interact")
def s_l1again():
    check("V08 same lantern not re-lit / no extra seed used", M("LitLanternCount") == 1 and M("CurrentSeeds") == 2, st())
    C["rd"] = M("RemainingTime"); tp(1300, -60)
def s_died1():
    check("V09 pit death counted once", M("DeathCount") == 1, st())
def s_resp1():
    p = pos()
    check("V10 respawn at PlayerStart (no checkpoint yet)", abs(p.x + 400) < 5, "x=%.0f" % p.x)
    check("V11 death keeps lit lantern + held seeds", M("LitLanternCount") == 1 and M("CurrentSeeds") == 2 and R["lan"][0].get_editor_property("bLit"), st())
    check("V12 timer kept running through death/respawn (not reset)", M("bTimerRunning") and M("RemainingTime") < C["rd"] - 0.9, "before %.2f after %.2f" % (C["rd"], M("RemainingTime")))
    tp(1700, 130)
def s_cp():
    check("V13 checkpoint activated", M("bHasCheckpoint"), str(M("RespawnLocation")))
    tp(2280, 110)
def s_resp2():
    p = pos()
    check("V14 spikes death -> respawn at checkpoint, progress kept", M("DeathCount") == 2 and abs(p.x - 1700) < 5 and M("LitLanternCount") == 1 and M("CurrentSeeds") == 2, "x=%.0f %s" % (p.x, st()))
    tp(2400, 420)
def s_l2(): inj("IA_LA_Interact")
def s_l2c():
    check("V15 Lantern_2 lit", M("LitLanternCount") == 2 and M("CurrentSeeds") == 1, st())
    tp(4230, 100)
def s_walk_goal2(): C["walk"] = True
def s_goal_locked2():
    C["walk"] = False
    check("V16 lighthouse still locked with 2/3 lanterns", not M("bLevelComplete") and not R["goal"].get_editor_property("bOpen") and "2/3" in str(M("MessageText")), "%s | %s" % (st(), M("MessageText")))
    tp(3400, 330)
def s_l3(): inj("IA_LA_Interact")
def s_l3c():
    check("V18 all 3 lanterns lit -> mission complete, lighthouse opens (not yet won)", M("LitLanternCount") == 3 and M("bMissionComplete") and R["goal"].get_editor_property("bOpen") and not M("bLevelComplete"), st())
    c = hud("TimerLabel").get_editor_property("color_and_opacity").get_editor_property("specified_color")
    C["white"] = (c.r > 0.9 and 0.6 < c.g < 0.9, htxt("TimerLabel"))
def s_wait15():
    return M("RemainingTime") < 14.6
def s_red():
    c = hud("TimerLabel").get_editor_property("color_and_opacity").get_editor_property("specified_color")
    check("V17 timer gold above 15s, red below 15s (real countdown)", C["white"][0] and c.r > 0.9 and c.g < 0.3 and "00:1" in htxt("TimerLabel"),
          "before=%s now=%s rgb=(%.2f,%.2f,%.2f)" % (C["white"][1], htxt("TimerLabel"), c.r, c.g, c.b))
def s_wait0():
    return M("bLevelFailed")
def s_failc():
    check("V19 time reaches 0 -> challenge failed, timer stopped", M("bLevelFailed") and not M("bTimerRunning") and M("RemainingTime") == 0, st())
    check("V20 fail message + R hint", "失敗" in str(M("MessageText")) and "R" in str(M("PromptText")), "%s | %s" % (M("MessageText"), M("PromptText")))
    C["d_fail"] = M("DeathCount")
    tp(4330, 110)        # drop the player right into the OPEN lighthouse trigger
def s_after_fail():
    check("V21 failed run cannot complete even inside open lighthouse", not M("bLevelComplete") and M("bLevelFailed"), st())
    mm = R["pawn"].get_movement_component().get_editor_property("movement_mode")
    check("V22 player movement disabled after failure", mm == unreal.MovementMode.MOVE_NONE, str(mm))
    check("V23 HUD shows 00:00 after failure", "00:00" in htxt("TimerLabel"), htxt("TimerLabel"))
    C["rem_fail"] = M("RemainingTime")
    inj("IA_LA_Restart")
def s_restart():
    refs()
    check("V24 R restart reloads L_Village and resets everything", "L_Village" in R["W"].get_path_name() and M("CurrentSeeds") == 3 and M("TotalCollectedSeeds") == 0
          and M("LitLanternCount") == 0 and M("DeathCount") == 0 and not M("bLevelFailed") and not M("bLevelComplete") and not M("bHasCheckpoint")
          and not any(l.get_editor_property("bLit") for l in R["lan"]) and not R["goal"].get_editor_property("bOpen"), st())
    check("V25 restart: timer back to ~60 and running, respawn = PlayerStart", M("bTimerRunning") and M("RemainingTime") > 57 and abs(M("RespawnLocation").x + 400) < 5
          and abs(pos().x + 400) < 5, "rem=%.2f respawn=%s" % (M("RemainingTime"), M("RespawnLocation")))
STEPS = [(0.6, s_init), (1.2, s_timer), (0.3, s_walk_goal), (1.0, s_goal_locked), (0.4, s_l1), (0.3, s_l1c), (0.3, s_l1again),
         (0.4, s_died1), (1.2, s_resp1), (0.4, s_cp), (1.4, s_resp2), (0.4, s_l2), (0.3, s_l2c), (0.3, s_walk_goal2), (1.0, s_goal_locked2),
         (0.4, s_l3), (0.3, s_l3c), (0.0, s_wait15), (0.1, s_red), (0.0, s_wait0), (0.3, s_failc), (0.8, s_after_fail), (2.5, s_restart)]
S = {"i": 0, "t": time.time() + STEPS[0][0]}
def fin():
    unreal.unregister_slate_post_tick_callback(S["h"])
    open(OUT, "w", encoding="utf-8").write("\n".join(RES + ["--"] + LOG))
def tick(dt):
    try:
        if C.get("walk"): inj("IA_LA_Move", 1.0)
        if time.time() >= S["t"]:
            if STEPS[S["i"]][1]() is False: return
            S["i"] += 1
            if S["i"] >= len(STEPS): fin(); return
            S["t"] = time.time() + STEPS[S["i"]][0]
    except Exception:
        import traceback; LOG.append(traceback.format_exc()); fin()
if os.path.exists(OUT): os.remove(OUT)
S["h"] = unreal.register_slate_post_tick_callback(tick)
