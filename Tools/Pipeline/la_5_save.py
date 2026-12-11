# Stage 5: save the Stage-5 UI / controller assets (explicit list only). Writes _Reports/save5_out.json
import unreal, os, json
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "_Reports", "save5_out.json")
L = ["/Game/LightAwakens/UI/WBP_LA_HUD", "/Game/LightAwakens/UI/WBP_LA_MainMenu", "/Game/LightAwakens/UI/WBP_LA_Instructions",
     "/Game/LightAwakens/UI/WBP_LA_Pause", "/Game/LightAwakens/UI/WBP_LA_Result",
     "/Game/LightAwakens/Blueprints/BP_LA_PlayerController", "/Game/LightAwakens/Blueprints/BP_LA_MenuPlayerController",
     "/Game/LightAwakens/Blueprints/BP_LA_MenuGameMode", "/Game/LightAwakens/Input/IA_LA_Pause", "/Game/LightAwakens/Input/IMC_LA_Default"]
R = {p: unreal.EditorAssetLibrary.save_asset(p, only_if_is_dirty=False) for p in L}
R["dirty_after"] = [p.get_name() for p in unreal.EditorLoadingAndSavingUtils.get_dirty_content_packages()]
R["dirty_maps"] = [p.get_name() for p in unreal.EditorLoadingAndSavingUtils.get_dirty_map_packages()]
json.dump(R, open(OUT, "w"), indent=1)
