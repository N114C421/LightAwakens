# Stage 5 PIE watcher (editor-side test tool): waits until the level-2 result appears, then samples for 6 s to verify
# the result shows once, never flips (win<->fail) and the HUD is hidden. Writes _Reports/ui5_watch_<tag>.json
#   py la_5_watch.py <tag>
import unreal, os, sys, json, time
tag = [a for a in sys.argv[1:] if not a.endswith(".py")][-1]
REP = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "_Reports")
OUT = os.path.join(REP, "ui5_watch_%s.json" % tag)
GS = unreal.GameplayStatics
UES = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
RC = unreal.load_class(None, "/Game/LightAwakens/UI/WBP_LA_Result.WBP_LA_Result_C")
S = {"t0": time.time(), "first": None, "samples": []}
def tick(dt):
    W = UES.get_game_world()
    if not W: return
    acts = GS.get_all_actors_of_class(W, unreal.Actor)
    mm = [a for a in acts if a.get_class().get_name() == "BP_LA_MissionManager_C"]
    if not mm: return
    m = mm[0]
    res = [w for w in unreal.ObjectIterator(unreal.UserWidget) if w.get_class() == RC and w.get_world() == W]
    fail, done = m.get_editor_property("bLevelFailed"), m.get_editor_property("bLevelComplete")
    if S["first"] is None and (fail or done or res):
        S["first"] = time.time()
        S["at_first"] = {"fail": fail, "done": done, "rem": round(m.get_editor_property("RemainingTime"), 3), "result_widgets": len(res)}
    if S["first"] is not None:
        if len(S["samples"]) < 400:
            S["samples"].append([round(time.time() - S["first"], 2), fail, done, len(res), sum(1 for w in res if w.is_in_viewport()),
                                 (str(res[0].get_editor_property("ResultTitle").get_text()) if res else "")])
        if time.time() - S["first"] > 6.0:
            unreal.unregister_slate_post_tick_callback(S["h"])
            sm = S["samples"]
            S["summary"] = {"max_result_widgets": max(s[3] for s in sm), "max_in_viewport": max(s[4] for s in sm),
                            "titles": sorted(set(s[5] for s in sm if s[5])), "fail_and_done_ever": any(s[1] and s[2] for s in sm),
                            "flipped": len(set((s[1], s[2]) for s in sm)) > 1}
            S["samples"] = sm[:5] + sm[-3:]
            json.dump(S, open(OUT, "w"), indent=1, default=str)
    elif time.time() - S["t0"] > 120:
        unreal.unregister_slate_post_tick_callback(S["h"]); S["timeout"] = True; json.dump(S, open(OUT, "w"), indent=1, default=str)
S["h"] = unreal.register_slate_post_tick_callback(tick)
