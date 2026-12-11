# Stage 5D copy: output renamed only (ui5d_case_<mode>.json).
# Stage 6A copy (output renamed). Stage 5C PIE edge-case drivers (editor-only test tool). Output: FinalArt/_Reports/ui5d_case_<mode>.json
#   jumpspam   : real IA_LA_Jump injection: 1 jump from the ground, then 8 more presses while airborne, then 1 jump after landing
#   cprepeat   : touch the first checkpoint, leave, touch it again (teleports, setup only)
#   lantern2   : at the nearest unlit lantern press E twice (real IA_LA_Interact); 2nd press is on a lit lantern (or with no seeds)
#   startclick : broadcast WBP_LA_MainMenu.BtnStart and immediately list the UI click AudioComponent (before the level unloads)
import unreal, json, os, sys, time
REP = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "_Reports")
mode = sys.argv[1]; OUT = os.path.join(REP, "ui5d_case_%s.json" % mode)
if os.path.exists(OUT): os.remove(OUT)
GS = unreal.GameplayStatics
W = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
R = {"mode": mode, "world": W.get_name(), "log": []}
def sub():   # the current world's subsystem (stale ones from earlier worlds can still exist)
    s = None
    for x in unreal.ObjectIterator(unreal.EnhancedInputLocalPlayerSubsystem):
        if x.get_world() == W or s is None: s = x
    return s
def ia(n): return unreal.load_asset("/Game/LightAwakens/Input/" + n)
def sfx(name):
    return [c.get_path_name().split(".")[-1] for c in unreal.ObjectIterator(unreal.AudioComponent)
            if c.get_editor_property("sound") and c.get_editor_property("sound").get_name() == name]
def finish():
    json.dump(R, open(OUT, "w"), indent=1, default=str)
def run_frames(steps):          # steps: dict frame -> callable ; ends at max frame
    st = {"n": 0}; last = max(steps)
    def tick(dt):
        try:
            st["n"] += 1
            if st["n"] in steps: steps[st["n"]]()
            if st["n"] >= last:
                unreal.unregister_slate_post_tick_callback(st["h"]); finish()
        except Exception as e:
            import traceback; R["err"] = traceback.format_exc(); unreal.unregister_slate_post_tick_callback(st["h"]); finish()
    st["h"] = unreal.register_slate_post_tick_callback(tick)
pawn = GS.get_player_pawn(W, 0)
def mv(): return pawn.get_movement_component()
def lg(tag, **k): R["log"].append(dict(tag=tag, gt=round(GS.get_time_seconds(W), 3), z=round(pawn.get_actor_location().z, 1) if pawn else None,
                                         falling=mv().is_falling() if pawn else None, **k))
if mode == "jumpspam":
    s = sub(); J = ia("IA_LA_Jump")
    def press(tag):
        s.inject_input_for_action(J, unreal.InputActionValue(), [], []) if False else s.inject_input_vector_for_action(J, unreal.Vector(1, 0, 0), [], [])
        lg(tag)
    steps = {5: lambda: lg("start")}
    steps[10] = lambda: press("ground press")
    for k in range(8): steps[16 + 3 * k] = (lambda k=k: press("air press %d" % k))
    steps[150] = lambda: lg("landed?")
    steps[155] = lambda: press("second ground press")
    steps[200] = lambda: lg("end")
    run_frames(steps)
elif mode == "cprepeat":
    cp = [a for a in GS.get_all_actors_of_class(W, unreal.Actor) if a.get_class().get_name() == "BP_LA_Checkpoint_C"]
    cp.sort(key=lambda a: a.get_actor_location().x); c = cp[0]; L = c.get_actor_location(); P0 = pawn.get_actor_location()
    def to(v, tag): pawn.set_actor_location(v, False, True); lg(tag, activated=c.get_editor_property("bActivated"))
    run_frames({5: lambda: lg("before", activated=c.get_editor_property("bActivated")),
                10: lambda: to(unreal.Vector(L.x, 0, L.z + 40), "touch 1"),
                60: lambda: to(unreal.Vector(L.x - 400, 0, L.z + 40), "leave"),
                110: lambda: to(unreal.Vector(L.x, 0, L.z + 40), "touch 2"),
                160: lambda: to(unreal.Vector(L.x - 400, 0, L.z + 40), "leave 2"),
                210: lambda: to(unreal.Vector(L.x, 0, L.z + 40), "touch 3"),
                260: lambda: lg("end", activated=c.get_editor_property("bActivated"))})
elif mode == "lantern2":
    MMC = unreal.load_object(None, "/Game/LightAwakens/Blueprints/BP_LA_MissionManager.BP_LA_MissionManager_C")
    m = GS.get_actor_of_class(W, MMC)
    lan = sorted([a for a in GS.get_all_actors_of_class(W, unreal.Actor) if a.get_class().get_name() == "BP_LA_Lantern_C" and not a.get_editor_property("bLit")],
                 key=lambda a: a.get_actor_location().x)[0]
    l = lan.get_actor_location(); s = sub(); E = ia("IA_LA_Interact")
    def st(tag): lg(tag, lit=lan.get_editor_property("bLit"), seeds=m.get_editor_property("CurrentSeeds"), litcount=m.get_editor_property("LitLanternCount"), msg=m.get_editor_property("MessageText"))
    def press(tag): s.inject_input_vector_for_action(E, unreal.Vector(1, 0, 0), [], []); st(tag)
    run_frames({5: lambda: (pawn.set_actor_location(unreal.Vector(l.x - 30, 0, l.z + 40), False, True), st("placed")),
                40: lambda: press("E #1"), 70: lambda: st("after E #1"),
                100: lambda: press("E #2"), 130: lambda: st("after E #2"),
                160: lambda: press("E #3"), 190: lambda: st("end")})
elif mode == "startclick":
    c = unreal.load_object(None, "/Game/LightAwakens/UI/WBP_LA_MainMenu.WBP_LA_MainMenu_C")
    w = [x for x in unreal.ObjectIterator(unreal.UserWidget) if x.get_class() == c and x.get_world() == W][0]
    before = sfx("SFX_LA_UI_Click")
    w.get_editor_property("BtnStart").on_clicked.broadcast()
    after = [(p, ) for p in sfx("SFX_LA_UI_Click") if p not in before]
    comps = [x for x in unreal.ObjectIterator(unreal.AudioComponent) if x.get_editor_property("sound") and x.get_editor_property("sound").get_name() == "SFX_LA_UI_Click" and x.get_path_name().split(".")[-1] not in before]
    R["new_click_components"] = [{"name": x.get_path_name(), "playing": x.is_playing(), "ui": x.get_editor_property("is_ui_sound"),
                                  "world": x.get_world().get_name() if x.get_world() else None} for x in comps]
    finish()
