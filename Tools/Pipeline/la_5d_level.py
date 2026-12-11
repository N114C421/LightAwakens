# Stage 5D: L_Village MissionManager instance LevelDisplayName 失光村莊 -> 永夜之村 (only this property), then return to the original map.
import json, traceback, unreal
OUT = "C:/Users/USER/Downloads/LightAwakens/FinalArt/_Reports/level5d_out.json"
R = {"err": []}
try:
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
    if ues.get_game_world(): raise RuntimeError("PIE running")
    dirty = [str(p.get_name()) for p in unreal.EditorLoadingAndSavingUtils.get_dirty_map_packages()]
    if dirty: raise RuntimeError("dirty maps %s" % dirty)
    orig = ues.get_editor_world().get_path_name().split(".")[0]; R["orig"] = orig
    R["load"] = les.load_level("/Game/LightAwakens/Maps/L_Village")
    cls = unreal.load_class(None, "/Game/LightAwakens/Blueprints/BP_LA_MissionManager.BP_LA_MissionManager_C")
    mms = unreal.GameplayStatics.get_all_actors_of_class(ues.get_editor_world(), cls)
    R["count"] = len(mms)
    for a in mms:
        old = a.get_editor_property("LevelDisplayName")
        R.setdefault("changes", []).append({"actor": a.get_actor_label(), "old": str(old)})
        if str(old) == "失光村莊":
            a.modify(); a.set_editor_property("LevelDisplayName", "永夜之村")
        R["changes"][-1]["new"] = str(a.get_editor_property("LevelDisplayName"))
        R["changes"][-1]["other"] = {k: str(a.get_editor_property(k)) for k in ["CompleteMessage", "GoalLockedText", "TimeLimit", "InitialSeeds", "RequiredLanterns", "NextLevelName"]}
    R["save"] = les.save_current_level()
    R["back"] = les.load_level(orig)
except Exception:
    R["err"].append(traceback.format_exc()[-1200:])
json.dump(R, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
