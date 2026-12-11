# Stage 5: give IA_LA_Pause a Pressed trigger (fires once per Esc press, also while paused). Writes _Reports/ia_trigger_out.json
import unreal, os, json
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "_Reports", "ia_trigger_out.json")
R = {}
try:
    ia = unreal.EditorAssetLibrary.load_asset("/Game/LightAwakens/Input/IA_LA_Pause")
    if len(ia.get_editor_property("triggers")) == 0:
        t = unreal.new_object(unreal.InputTriggerPressed, outer=ia)
        ia.set_editor_property("triggers", [t])
    ia.set_editor_property("trigger_when_paused", True)
    unreal.EditorAssetLibrary.save_asset("/Game/LightAwakens/Input/IA_LA_Pause", only_if_is_dirty=False)
    R["triggers"] = [x.get_class().get_name() for x in ia.get_editor_property("triggers")]
    R["twp"] = ia.get_editor_property("trigger_when_paused")
except Exception as e:
    import traceback; R["err"] = traceback.format_exc()
json.dump(R, open(OUT, "w"), indent=1)
