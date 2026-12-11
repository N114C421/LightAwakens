# Stage 5D: reset LogoZH / Tagline slot left padding to 0 (measured: Slate already centres letter-spaced text), compile + save.
import json, unreal, traceback
R = {"err": []}
try:
    if unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world(): raise RuntimeError("PIE running")
    p = "/Game/LightAwakens/UI/WBP_LA_MainMenu"; bp = unreal.load_asset(p)
    for n in ("LogoZH", "Tagline"):
        sl = unreal.find_object(None, p + ".WBP_LA_MainMenu:WidgetTree." + n).get_editor_property("slot")
        op = sl.get_editor_property("padding"); sl.modify()
        sl.set_editor_property("padding", unreal.Margin(0, op.top, 0, op.bottom))
        np = sl.get_editor_property("padding"); R[n] = [np.left, np.top, np.right, np.bottom]
    unreal.BlueprintEditorLibrary.compile_blueprint(bp)
    R["status"] = str(bp.get_editor_property("status")); R["saved"] = unreal.EditorAssetLibrary.save_asset(p, only_if_is_dirty=False)
except Exception: R["err"].append(traceback.format_exc()[-800:])
json.dump(R, open("C:/Users/USER/Downloads/LightAwakens/FinalArt/_Reports/pad5d_out.json", "w"), indent=1)
