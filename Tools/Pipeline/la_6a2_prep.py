# Stage 6A2 pre-package check (read-only except the in-memory ProjectVersion, which mirrors DefaultGame.ini).
#   py la_6a2_prep.py [setver]  -> _Reports/status6a2_prepkg.json
import unreal, os, json, sys
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "_Reports", "status6a2_prepkg.json")
if os.path.exists(OUT): os.remove(OUT)
R = {"blueprints": {}}
S = unreal.find_object(None, "/Script/EngineSettings.Default__GeneralProjectSettings")
if "setver" in sys.argv:
    pass  # version set via ObjectTools (property not exposed to Python)
ar = unreal.AssetRegistryHelpers.get_asset_registry()
for d in ar.get_assets_by_path("/Game/LightAwakens", recursive=True):
    if str(d.asset_class_path.asset_name) in ("Blueprint", "WidgetBlueprint"):
        p = str(d.package_name)
        bp = unreal.load_asset(p)
        R["blueprints"][p] = str(bp.get_editor_property("status")).split(".")[-1].split(":")[0]
R["bp_count"] = len(R["blueprints"])
R["bp_not_up_to_date"] = [p for p, s in R["blueprints"].items() if s != "BS_UP_TO_DATE"]
R["dirty_content"] = [x.get_name() for x in unreal.EditorLoadingAndSavingUtils.get_dirty_content_packages()]
R["dirty_maps"] = [x.get_name() for x in unreal.EditorLoadingAndSavingUtils.get_dirty_map_packages()]
G = unreal.find_object(None, "/Script/EngineSettings.Default__GameMapsSettings")
R["game_default_map"] = str(G.get_editor_property("game_default_map"))
try:
    R["pie_running"] = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor()
except Exception as e:
    R["pie_running"] = "ERR " + str(e)[:80]
json.dump(R, open(OUT, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
