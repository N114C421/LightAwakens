# Stage 5C fix (user listening feedback 2026-12-10): SFX_LA_Jump volume 0.40 -> 0.25. WAV untouched.
import unreal, json
P = "/Game/LightAwakens/Audio/SFX/SFX_LA_Jump"
a = unreal.EditorAssetLibrary.load_asset(P)
before = a.get_editor_property("volume")
a.set_editor_property("volume", 0.25)
saved = unreal.EditorAssetLibrary.save_asset(P, only_if_is_dirty=False)
out = {"before": before, "after": a.get_editor_property("volume"), "saved": saved,
       "all": {n: round(unreal.EditorAssetLibrary.load_asset("/Game/LightAwakens/Audio/" + n).get_editor_property("volume"), 3)
               for n in ["BGM/BGM_LA_Menu","BGM/BGM_LA_Forest","BGM/BGM_LA_Village"] + ["SFX/SFX_LA_" + s for s in
               ["Collect","Lantern","Checkpoint","Jump","Death","Gate","Warning","Victory","Failure","UI_Click"]]}}
json.dump(out, open("C:/Users/USER/Downloads/LightAwakens/FinalArt/_Reports/jumpvol5c_out.json","w"), indent=1)
