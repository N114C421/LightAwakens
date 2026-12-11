# Stage 5E fix-up: KeyDesc4 "重新挑戰目前關卡" overflowed the key column past the divider (PIE screenshot) ->
# "重新挑戰本關" (same 6-character length as the original "重新開始本關"). Text only.
#   py la_5e_text2.py   -> FinalArt/_Reports/apply5e_text2.json
import unreal, json
P = "/Game/LightAwakens/UI/WBP_LA_Instructions"; R = {}
unreal.load_asset(P)
t = unreal.find_object(None, P + ".WBP_LA_Instructions:WidgetTree.KeyDesc4")
R["old"] = str(t.get_editor_property("text"))
if R["old"] == "重新挑戰目前關卡":
    t.modify(); t.set_editor_property("text", unreal.Text("重新挑戰本關"))
    bp = unreal.load_asset(P); unreal.BlueprintEditorLibrary.compile_blueprint(bp)
    R["status"] = str(bp.get_editor_property("status")); R["saved"] = unreal.EditorAssetLibrary.save_asset(P, only_if_is_dirty=False)
R["new"] = str(t.get_editor_property("text"))
json.dump(R, open("C:/Users/USER/Downloads/LightAwakens/FinalArt/_Reports/apply5e_text2.json", "w", encoding="utf-8"), ensure_ascii=False)
