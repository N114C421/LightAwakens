# Stage 5 final: compile + save every Stage-5 asset and the read-dirtied (unchanged) BPs. Writes _Reports/save5_final_out.json
import unreal, os, json
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "_Reports", "save5_final_out.json")
BP = ["/Game/LightAwakens/UI/WBP_LA_HUD", "/Game/LightAwakens/UI/WBP_LA_MainMenu", "/Game/LightAwakens/UI/WBP_LA_Instructions",
      "/Game/LightAwakens/UI/WBP_LA_Pause", "/Game/LightAwakens/UI/WBP_LA_Result",
      "/Game/LightAwakens/Blueprints/BP_LA_PlayerController", "/Game/LightAwakens/Blueprints/BP_LA_MenuPlayerController",
      "/Game/LightAwakens/Blueprints/BP_LA_MenuGameMode", "/Game/LightAwakens/Blueprints/BP_LA_Player",
      "/Game/LightAwakens/Blueprints/BP_LA_MissionManager", "/Game/LightAwakens/Blueprints/BP_LA_Lantern"]
OTHER = ["/Game/LightAwakens/Input/IA_LA_Pause", "/Game/LightAwakens/Input/IMC_LA_Default", "/Game/LightAwakens/Maps/L_MainMenu"]
R = {"compile": {}, "save": {}}
for p in BP:
    bp = unreal.load_asset(p)
    unreal.BlueprintEditorLibrary.compile_blueprint(bp)
    R["compile"][p] = str(bp.get_editor_property("status")) if hasattr(bp, "status") else "compiled"
for p in BP + OTHER:
    R["save"][p] = unreal.EditorAssetLibrary.save_asset(p, only_if_is_dirty=False)
R["dirty_after"] = [p.get_name() for p in unreal.EditorLoadingAndSavingUtils.get_dirty_content_packages()]
R["dirty_maps"] = [p.get_name() for p in unreal.EditorLoadingAndSavingUtils.get_dirty_map_packages()]
json.dump(R, open(OUT, "w"), indent=1)
