# Stage 5E copy: output renamed only (stage5e_*). No pause checks existed in this test.
# Stage 5D copy: output renamed; added checks that the checkpoint / death messages use 重生點 (text-only revision).
# Stage 5C copy (output file renamed only).
# Stage 5 copy of la_stage2_test.py: HUD widget names + text formats updated to the redesigned WBP_LA_HUD.
# Stage 2 automated PIE acceptance test. Run during PIE:  py "<this file>"
# Uses teleports + real Enhanced Input injection (Interact/Move/Jump). Writes stage2_test_out.txt
import unreal, os, time
OUT = os.path.join(unreal.Paths.project_saved_dir(), "LAScripts", "stage5e_stage2_test_out.txt")
W = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
GS = unreal.GameplayStatics
pc = GS.get_player_controller(W, 0)
pawn = pc.get_controlled_pawn()
def find(cls_name):
    return [a for a in GS.get_all_actors_of_class(W, unreal.Actor) if a.get_class().get_name() == cls_name]
mgr = find("BP_LA_MissionManager_C")[0]
lanterns = sorted(find("BP_LA_Lantern_C"), key=lambda a: a.get_actor_location().x)
goal = find("BP_LA_Goal_C")[0]
sub = None
for s in unreal.ObjectIterator(unreal.EnhancedInputLocalPlayerSubsystem):
    sub = s
hud = None
for w in unreal.ObjectIterator(unreal.UserWidget):
    if w.get_class().get_name() == "WBP_LA_HUD_C" and w.get_world() == W:
        hud = w
A = {n: unreal.load_asset("/Game/LightAwakens/Input/" + n) for n in ("IA_LA_Move", "IA_LA_Jump", "IA_LA_Interact")}
LOG = []; RES = []
def log(s): LOG.append(str(s))
def M(n): return mgr.get_editor_property(n)
def state():
    return "Total=%d Cur=%d Lit=%d Deaths=%d Done=%s LvlDone=%s HasCP=%s" % (M("TotalCollectedSeeds"), M("CurrentSeeds"),
        M("LitLanternCount"), M("DeathCount"), M("bMissionComplete"), M("bLevelComplete"), M("bHasCheckpoint"))
def hudtxt():
    if not hud: return "NO HUD"
    return " | ".join(str(hud.get_editor_property(n).get_text()) for n in
                      ("LevelName", "CollectLabel", "SeedNowLabel", "LanternLabel", "DeathLabel", "PromptLabel", "MessageLabel"))
def check(name, cond, extra=""):
    RES.append("%s  %s  %s" % ("PASS" if cond else "FAIL", name, extra)); log(("PASS " if cond else "FAIL ") + name + " " + extra)
def tp(x, z):
    pawn.set_actor_location(unreal.Vector(x, 0, z), False, True)
    pawn.get_movement_component().stop_movement_immediately()
def inject(n, v=1.0):
    sub.inject_input_vector_for_action(A[n], unreal.Vector(v, 0, 0), [], [])
def pos(): return pawn.get_actor_location()
def hud_matches():
    t = hudtxt()
    exp = ["%d / %d" % (M("TotalCollectedSeeds"), M("RequiredSeeds")), "持有火種：%d" % M("CurrentSeeds"),
           "路燈：%d / %d | %d |" % (M("LitLanternCount"), M("RequiredLanterns"), M("DeathCount"))]
    return all(e in t for e in exp), t
SEEDS = [(500, 260), (770, 380), (820, -80), (1950, 620), (3000, 260)]
ctx = {}
# ---- steps: (wait_seconds_before, callable)
def s_init():
    log("init " + state()); log("HUD: " + hudtxt())
    check("01 initial state zero", M("TotalCollectedSeeds") == 0 and M("CurrentSeeds") == 0 and M("LitLanternCount") == 0 and not M("bMissionComplete"))
    check("02 required values from level config", M("RequiredSeeds") == 5 and M("RequiredLanterns") == 3, "req=%d/%d" % (M("RequiredSeeds"), M("RequiredLanterns")))
    check("03 HUD exists and title", hud is not None and "沉睡森林" in hudtxt(), hudtxt())
    tp(150, 100)
def s_lantern_noseed_prompt():
    check("04 prompt shown near unlit lantern", "E" in str(M("PromptText")) and pawn.get_editor_property("NearbyLantern") == lanterns[0], "prompt=%s" % M("PromptText"))
    inject("IA_LA_Interact")
def s_lantern_noseed_result():
    check("05 cannot light with 0 seeds", not lanterns[0].get_editor_property("bLit") and M("LitLanternCount") == 0, "msg=%s" % M("MessageText"))
    check("06 'not enough seeds' message", "不足" in str(M("MessageText")))
    tp(-350, 100)
def s_leave():
    check("07 leaving clears prompt/nearby", str(M("PromptText")) == "" and pawn.get_editor_property("NearbyLantern") is None)
    tp(*SEEDS[0])
def s_seed1_away():
    tp(SEEDS[0][0], SEEDS[0][1] + 300)   # leave immediately (seed not yet destroyed)
def s_seed1_back():
    tp(*SEEDS[0])
def s_seed1_check():
    check("08 collect seed (both counters +1)", M("TotalCollectedSeeds") == 1 and M("CurrentSeeds") == 1, state())
    check("09 same seed not counted twice", M("TotalCollectedSeeds") == 1)
    check("10 collected seed destroyed", len(find("BP_LA_FireSeed_C")) == 4, "remaining=%d" % len(find("BP_LA_FireSeed_C")))
    ok, t = hud_matches(); check("11 HUD matches after collect", ok, t)
    tp(-350, 100)
def s_far_interact():
    inject("IA_LA_Interact")
def s_far_check():
    check("12 cannot light when far away (has seed)", M("LitLanternCount") == 0 and M("CurrentSeeds") == 1, state())
    tp(150, 100)
def s_light1():
    inject("IA_LA_Interact")
def s_light1_check():
    l = lanterns[0]
    spr = l.get_components_by_class(unreal.PaperSpriteComponent)
    names = {c.get_name(): c for c in spr}
    check("13 lantern lit & seed consumed", l.get_editor_property("bLit") and M("LitLanternCount") == 1 and M("CurrentSeeds") == 0, state())
    check("14 total not reduced by consumption", M("TotalCollectedSeeds") == 1)
    check("15 lit sprite + glow visible", names["LampSprite"].get_sprite().get_name() == "S_LA_HD_Lantern_On" and names["GlowSprite"].is_visible(),
          "%s glow=%s" % (names["LampSprite"].get_sprite().get_name(), names["GlowSprite"].is_visible()))
    tp(*SEEDS[1])
def s_seed2_then_back():
    tp(150, 100)
def s_relight():
    inject("IA_LA_Interact")
def s_relight_check():
    check("16 lit lantern not re-lit / no seed spent", M("LitLanternCount") == 1 and M("CurrentSeeds") == 1, state())
    ok, t = hud_matches(); check("17 HUD matches", ok, t)
    tp(3480, 100)
def s_goal_push():
    ctx["push_t"] = time.time()
def s_goal_check():
    check("18 goal closed & blocks player", not goal.get_editor_property("bOpen") and pos().x < 3600, "x=%.1f open=%s" % (pos().x, goal.get_editor_property("bOpen")))
    check("19 goal shows remaining-task hint", "尚未" in str(M("MessageText")), str(M("MessageText")))
    tp(2464, -120)   # drop into deep pit B (no checkpoint yet)
def s_death1_check():
    ctx["d1"] = M("DeathCount")
    check("20 death zone kills (count 1, no double count)", M("DeathCount") == 1, state())
def s_respawn1_check():
    p = pos(); v = pawn.get_velocity()
    check("21b death message uses 重生點", str(M("MessageText")) == "你倒下了……回到最近啟用的重生點", str(M("MessageText")))
    check("21 respawn at PlayerStart when no checkpoint", abs(p.x - (-400)) < 5, "pos=(%.1f,%.1f)" % (p.x, p.z))
    check("22 progress kept after death", M("TotalCollectedSeeds") == 2 and M("LitLanternCount") == 1 and M("CurrentSeeds") == 1, state())
    tp(2150, 130)
def s_cp_check():
    check("23 checkpoint activated", M("bHasCheckpoint"), "respawn=%s" % M("RespawnLocation"))
    check("23b checkpoint message is 已啟用重生點", str(M("MessageText")) == "已啟用重生點", str(M("MessageText")))
    tp(1580, 110)   # onto ground spikes
def s_death2_respawn():
    p = pos(); v = pawn.get_velocity()
    check("24b death message after checkpoint", str(M("MessageText")) == "你倒下了……回到最近啟用的重生點", str(M("MessageText")))
    check("24 spikes kill & respawn at checkpoint", M("DeathCount") == 2 and abs(p.x - 2150) < 5, "pos=(%.1f,%.1f) %s" % (p.x, p.z, state()))
    check("25 velocity cleared on respawn (|vx|<1)", abs(v.x) < 1.0, "v=(%.1f,%.1f)" % (v.x, v.z))
    ok, t = hud_matches(); check("26 HUD matches after deaths", ok, t)
    tp(*SEEDS[2])
def s_seed3(): tp(*SEEDS[3])
def s_seed4(): tp(*SEEDS[4])
def s_seed5_check():
    check("27 all 5 seeds collected", M("TotalCollectedSeeds") == 5 and M("CurrentSeeds") == 4, state())
    check("28 mission not complete with only 1 lantern", not M("bMissionComplete") and not goal.get_editor_property("bOpen"))
    tp(1150, 100)
def s_l2(): inject("IA_LA_Interact")
def s_l2b(): tp(3300, 100)
def s_l3(): inject("IA_LA_Interact")
def s_complete_check():
    check("29 mission complete after 5 seeds + 3 lanterns", M("bMissionComplete") and M("LitLanternCount") == 3, state())
    door = [c for c in goal.get_components_by_class(unreal.PaperSpriteComponent)][0]
    check("30 goal opened (sprite + collision off)", goal.get_editor_property("bOpen") and door.get_sprite().get_name() == "S_LA_HD_ForestGate_Open", door.get_sprite().get_name())
    check("31 completion message", "完成" in str(M("MessageText")), str(M("MessageText")))
    tp(3450, 100)
def s_walk_goal(): ctx["walk"] = True
def s_goal_reached():
    ctx["walk"] = False
    check("32 player passes open goal & level complete", M("bLevelComplete") and pos().x > 3480, "x=%.1f %s" % (pos().x, state()))
    log("final HUD: " + hudtxt())
    ok, t = hud_matches(); check("33 HUD matches at end", ok, t)
STEPS = [(0.5, s_init), (0.4, s_lantern_noseed_prompt), (0.3, s_lantern_noseed_result), (0.3, s_leave),
         (0.05, s_seed1_away), (0.05, s_seed1_back), (0.5, s_seed1_check), (0.3, s_far_interact), (0.3, s_far_check),
         (0.4, s_light1), (0.3, s_light1_check), (0.4, s_seed2_then_back), (0.4, s_relight), (0.3, s_relight_check),
         (0.3, s_goal_push), (1.2, s_goal_check), (0.4, s_death1_check), (1.0, s_respawn1_check), (0.4, s_cp_check),
         (1.2, s_death2_respawn), (0.4, s_seed3), (0.4, s_seed4), (0.4, s_seed5_check), (0.4, s_l2), (0.3, s_l2b),
         (0.4, s_l3), (0.4, s_complete_check), (0.3, s_walk_goal), (1.5, s_goal_reached)]
st = {"i": 0, "next": time.time() + STEPS[0][0], "h": None}
def finish():
    unreal.unregister_slate_post_tick_callback(st["h"])
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(RES) + "\n\n--- log ---\n" + "\n".join(LOG))
def tick(dt):
    try:
        if ctx.get("walk") or (st["i"] > 0 and STEPS[st["i"] - 1][1] is s_goal_push and st["i"] < len(STEPS) and STEPS[st["i"]][1] is s_goal_check):
            inject("IA_LA_Move", 1.0)
        if time.time() >= st["next"]:
            STEPS[st["i"]][1]()
            st["i"] += 1
            if st["i"] >= len(STEPS):
                finish(); return
            st["next"] = time.time() + STEPS[st["i"]][0]
    except Exception:
        import traceback; LOG.append(traceback.format_exc()); finish()
if os.path.exists(OUT): os.remove(OUT)
st["h"] = unreal.register_slate_post_tick_callback(tick)
