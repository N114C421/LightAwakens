# Stage 5E fix-up: in-game key hint WBP_LA_HUD.HelpLabel still listed "Esc 暫停" (found in the PIE HUD screenshot;
# the 5D string scan skipped it because of its full-width spaces). Text only: drop the Esc part, R wording aligned
# with the instructions panel ("重新挑戰"). Font / position / colour untouched.
#   py la_5e_text3.py   -> FinalArt/_Reports/apply5e_text3.json
import unreal, json
P = "/Game/LightAwakens/UI/WBP_LA_HUD"; R = {}
OLD = "A/D 移動\u3000Space 跳躍\u3000E 點燈\u3000R 重新開始\u3000Esc 暫停"
NEW = "A/D 移動\u3000Space 跳躍\u3000E 點燈\u3000R 重新挑戰"
unreal.load_asset(P)
t = unreal.find_object(None, P + ".WBP_LA_HUD:WidgetTree.HelpLabel")
R["old"] = str(t.get_editor_property("text")); R["matched"] = R["old"] == OLD
if R["matched"]:
    t.modify(); t.set_editor_property("text", unreal.Text(NEW))
    bp = unreal.load_asset(P); unreal.BlueprintEditorLibrary.compile_blueprint(bp)
    R["status"] = str(bp.get_editor_property("status")); R["saved"] = unreal.EditorAssetLibrary.save_asset(P, only_if_is_dirty=False)
R["new"] = str(t.get_editor_property("text"))
json.dump(R, open("C:/Users/USER/Downloads/LightAwakens/FinalArt/_Reports/apply5e_text3.json", "w", encoding="utf-8"), ensure_ascii=False)
