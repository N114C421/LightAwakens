# Stage 4E: discard the in-memory dirty state of BP_LA_Goal (set dirty by a read-only graph read, never edited)
# by reloading the package from disk. Writes nothing to disk. Output: _Reports/discard_goal_out.json
import unreal, os, json
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "_Reports", "discard_goal_out.json")
R = {}
try:
    pkg = unreal.find_package("/Game/LightAwakens/Blueprints/BP_LA_Goal") if hasattr(unreal, "find_package") else None
    if pkg is None:
        pkg = unreal.EditorAssetLibrary.load_asset("/Game/LightAwakens/Blueprints/BP_LA_Goal").get_outermost()
    R["dirty_before"] = [p.get_name() for p in unreal.EditorLoadingAndSavingUtils.get_dirty_content_packages()]
    unreal.EditorLoadingAndSavingUtils.reload_packages([pkg])
    R["dirty_after"] = [p.get_name() for p in unreal.EditorLoadingAndSavingUtils.get_dirty_content_packages()]
    R["dirty_maps_after"] = [p.get_name() for p in unreal.EditorLoadingAndSavingUtils.get_dirty_map_packages()]
except Exception:
    import traceback; R["error"] = traceback.format_exc()
json.dump(R, open(OUT, "w"), indent=1, default=str)
