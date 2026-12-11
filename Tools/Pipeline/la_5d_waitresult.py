# Stage 5D test helper: write FinalArt/_Reports/result5d_<tag>.json once WBP_LA_Result has been in the viewport for 1.5 s
# (records failed/complete flags). Editor-side only.   py la_5d_waitresult.py <tag>
import unreal, sys, time, json
a = [x for x in sys.argv[1:] if not x.endswith(".py")]; TAG = a[0] if a else "x"
OUT = "C:/Users/USER/Downloads/LightAwakens/FinalArt/_Reports/result5d_%s.json" % TAG
st = {"seen": None, "t0": time.time()}
def tick(dt):
    W = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
    if not W or time.time() - st["t0"] > 180:
        unreal.unregister_slate_post_tick_callback(st["h"]); json.dump({"timeout": True}, open(OUT, "w")); return
    res = [w for w in unreal.ObjectIterator(unreal.UserWidget) if w.get_world() == W and w.get_class().get_name() == "WBP_LA_Result_C" and w.is_in_viewport()]
    if not res: st["seen"] = None; return
    if st["seen"] is None: st["seen"] = time.time()
    if time.time() - st["seen"] < 1.5: return
    unreal.unregister_slate_post_tick_callback(st["h"])
    m = [x for x in unreal.GameplayStatics.get_all_actors_of_class(W, unreal.Actor) if x.get_class().get_name() == "BP_LA_MissionManager_C"][0]
    json.dump({"failed": m.get_editor_property("bLevelFailed"), "complete": m.get_editor_property("bLevelComplete"),
               "remaining": m.get_editor_property("RemainingTime"), "results_in_viewport": len(res), "world": W.get_path_name()}, open(OUT, "w"))
st["h"] = unreal.register_slate_post_tick_callback(tick)
