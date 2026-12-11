# Stage 5E PIE test (editor-side test tool only, never a game runtime dependency): Esc must NOT pause the game.
# Replaces the old "Esc pauses / resumes" checks. Run during PIE in L_Forest or L_Village:
#   py la_5e_esctest.py <tag>      -> FinalArt/_Reports/esc5e_<tag>.json
# Over ~4 s of game time it holds real Move input (IA_LA_Move, right), jumps once (IA_LA_Jump) and fires the old pause
# action IA_LA_Pause 20 times (12 spaced presses + a burst of 8 on consecutive frames), the only path Esc ever had.
# Static checks: no Escape key in IMC_LA_Default / in the live mapping query for IA_LA_Pause.
# Checks every frame: game not paused, no WBP_LA_Pause instance in any world, cursor not shown, PC.bPaused false.
# Checks across the run: timer keeps counting (village), moving platform moves, pawn moves + jumps, flipbook animates,
# parallax layers move with the camera, BGM component keeps PLAYING and AudioManager.bMusicPaused stays false.
import unreal, os, sys, json, time
args = [a for a in sys.argv[1:] if not a.endswith(".py")]
TAG = args[0] if args else "x"
OUT = "C:/Users/USER/Downloads/LightAwakens/FinalArt/_Reports/esc5e_%s.json" % TAG
if os.path.exists(OUT): os.remove(OUT)
GS = unreal.GameplayStatics
W = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
IA = {n: unreal.load_asset("/Game/LightAwakens/Input/" + n) for n in ("IA_LA_Move", "IA_LA_Jump", "IA_LA_Pause")}
PAUSE_CLS = unreal.load_class(None, "/Game/LightAwakens/UI/WBP_LA_Pause.WBP_LA_Pause_C")
R = {"tag": TAG, "world": W.get_path_name(), "checks": [], "samples": [], "esc_presses": 0}
def check(name, ok, info=""): R["checks"].append(["PASS" if ok else "FAIL", name, str(info)])
def sub():
    s = None
    for x in unreal.ObjectIterator(unreal.EnhancedInputLocalPlayerSubsystem):
        if x.get_world() == W or s is None: s = x
    return s
S = sub()
pc = GS.get_player_controller(W, 0); pawn = GS.get_player_pawn(W, 0)
acts = GS.get_all_actors_of_class(W, unreal.Actor)
def cls(n): return [a for a in acts if a.get_class().get_name() == n]
mgr = cls("BP_LA_MissionManager_C")[0]
plats = cls("BP_LA_MovingPlatform_C")
audm = cls("BP_LA_AudioManager_C")
par = cls("BP_LA_ParallaxBackground_C")
spr = pawn.get_editor_property("sprite")
def bgm():
    out = []
    for c in unreal.ObjectIterator(unreal.AudioComponent):
        try:
            if c.get_world() != W: continue
            s = c.get_editor_property("sound")
            if s and s.get_name().startswith("BGM_LA"): out.append([s.get_name(), str(c.get_play_state()).split(".")[-1].split(":")[0]])
        except Exception: pass
    return out
def pause_widgets():
    # every live WBP_LA_Pause object except the class default object (Default__WBP_LA_Pause_C, always present once loaded)
    a = [w for w in unreal.ObjectIterator(unreal.UserWidget) if w.get_class() == PAUSE_CLS and not w.get_name().startswith("Default__")]
    return {"any": len(a), "in_viewport": sum(1 for w in a if w.is_in_viewport()), "paths": [w.get_path_name() for w in a][:5]}
def par_pos():
    out = []
    for p in par:
        for c in p.get_components_by_class(unreal.PaperGroupedSpriteComponent):
            l = c.get_editor_property("relative_location"); out.append([c.get_name(), round(l.x, 2)])
    return out
def snap(tag):
    l = pawn.get_actor_location()
    d = {"tag": tag, "gt": round(GS.get_time_seconds(W), 3), "paused": GS.is_game_paused(W),
         "cursor": pc.get_editor_property("show_mouse_cursor"), "bPaused": pc.get_editor_property("bPaused"),
         "pause_w": pause_widgets(), "x": round(l.x, 1), "z": round(l.z, 1),
         "time": round(mgr.get_editor_property("RemainingTime"), 3), "timer_running": mgr.get_editor_property("bTimerRunning"),
         "plat": [[round(p.get_actor_location().x, 1), round(p.get_actor_location().z, 1)] for p in plats],
         "fb": spr.get_flipbook().get_name() if spr.get_flipbook() else None, "fbpos": round(spr.get_playback_position(), 3),
         "bgm": bgm(), "music_paused": [a.get_editor_property("bMusicPaused") for a in audm], "par": par_pos(),
         "input_ignored": [pc.is_move_input_ignored(), pc.is_look_input_ignored()]}
    R["samples"].append(d); return d

# static checks
imc = unreal.load_asset("/Game/LightAwakens/Input/IMC_LA_Default")
keys = [(m.get_editor_property("action").get_name(), str(m.get_editor_property("key").get_editor_property("key_name")))
        for m in imc.get_editor_property("default_key_mappings").get_editor_property("mappings")]
check("E0a IMC_LA_Default has no Escape key and no IA_LA_Pause mapping", not any(k == "Escape" or a == "IA_LA_Pause" for a, k in keys), keys)
try:
    q = [str(k.get_editor_property("key_name")) for k in S.query_keys_mapped_to_action(IA["IA_LA_Pause"])]
    check("E0b live input subsystem maps no key to IA_LA_Pause", len(q) == 0, q)
except Exception as e:
    check("E0b live input subsystem maps no key to IA_LA_Pause", False, "query failed: %s" % e)

st = {"n": 0, "t0": None, "esc_frames": set(), "maxz": -1e9, "per_frame": []}
def tick(dt):
    try:
        st["n"] += 1; n = st["n"]
        if n == 2: st["base"] = snap("base")
        if 3 <= n:
            S.inject_input_vector_for_action(IA["IA_LA_Move"], unreal.Vector(1, 0, 0), [], [])
        if n == 30: S.inject_input_vector_for_action(IA["IA_LA_Jump"], unreal.Vector(1, 0, 0), [], [])
        esc = (n >= 10 and n <= 130 and n % 10 == 0) or (150 <= n < 158)
        if esc:
            S.inject_input_vector_for_action(IA["IA_LA_Pause"], unreal.Vector(1, 0, 0), [], []); R["esc_presses"] += 1
        if n >= 4:
            pw = pause_widgets()
            st["per_frame"].append([GS.is_game_paused(W), pw["any"], pc.get_editor_property("show_mouse_cursor"), pc.get_editor_property("bPaused")])
            st["maxz"] = max(st["maxz"], pawn.get_actor_location().z)
            fb = spr.get_flipbook(); st.setdefault("fbs", set()).add(fb.get_name() if fb else None)
            pp = round(spr.get_playback_position(), 3); st["fbmoves"] = st.get("fbmoves", 0) + (1 if pp != st.get("pp") else 0); st["pp"] = pp
        if n in (60, 120, 165): snap("f%d" % n)
        if n == 230:
            unreal.unregister_slate_post_tick_callback(st["h"]); finish()
    except Exception:
        import traceback; R["err"] = traceback.format_exc(); unreal.unregister_slate_post_tick_callback(st["h"]); finish()

def finish():
    b = st["base"]; e = snap("end")
    pf = st["per_frame"]; dgt = e["gt"] - b["gt"]
    R["frames"] = len(pf); R["game_seconds"] = round(dgt, 3)
    check("E1 game never paused on any frame (%d frames, %d Esc presses)" % (len(pf), R["esc_presses"]), not any(f[0] for f in pf))
    check("E2 no WBP_LA_Pause instance created or shown (any world)", not any(f[1] for f in pf) and e["pause_w"]["any"] == 0, e["pause_w"])
    check("E3 mouse cursor never shown", not any(f[2] for f in pf) and not b["cursor"])
    check("E4 PC.bPaused stays false", not any(f[3] for f in pf))
    check("E5 player input not blocked", e["input_ignored"] == [False, False], e["input_ignored"])
    check("E6 game time advanced normally", dgt > 2.0, dgt)
    check("E7 pawn moved right while Esc was pressed", e["x"] - b["x"] > 150, [b["x"], e["x"]])
    check("E8 pawn jumped (max z above start)", st["maxz"] - b["z"] > 60, [b["z"], round(st["maxz"], 1)])
    fbs = sorted(str(x) for x in st.get("fbs", set()))
    check("E9 character flipbook animates (every-frame record: >=2 flipbooks played, playback advanced)", len(fbs) >= 2 and st.get("fbmoves", 0) > 20, [fbs, st.get("fbmoves")])
    if b["timer_running"]:
        dt = b["time"] - e["time"]
        check("E10 level-2 timer kept counting (delta = game time)", abs(dt - dgt) < 0.1 and e["timer_running"], [b["time"], e["time"], round(dt, 3), dgt])
    else:
        check("E10 timer (level 1 has no time limit)", not mgr.get_editor_property("bUseTimeLimit"), "bUseTimeLimit=%s" % mgr.get_editor_property("bUseTimeLimit"))
    if plats:
        check("E11 moving platform kept moving", b["plat"] != e["plat"], [b["plat"], e["plat"]])
    else:
        R["checks"].append(["N/A", "E11 moving platform", "no moving platform in this level"])
    check("E12 parallax layers moved with the camera", b["par"] != e["par"] and len(e["par"]) > 0, [b["par"], e["par"]])
    pl = lambda s: [x for x in s["bgm"] if x[1] in ("PLAYING", "FADING_IN")]
    check("E13 BGM keeps playing (component PLAYING, bMusicPaused false) at every sample",
          all(len(pl(s)) >= 1 and not any(s["music_paused"]) for s in R["samples"]), [(s["tag"], s["bgm"], s["music_paused"]) for s in R["samples"]])
    R["summary"] = "%d/%d PASS" % (sum(1 for c in R["checks"] if c[0] == "PASS"), sum(1 for c in R["checks"] if c[0] != "N/A"))
    json.dump(R, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
st["h"] = unreal.register_slate_post_tick_callback(tick)
