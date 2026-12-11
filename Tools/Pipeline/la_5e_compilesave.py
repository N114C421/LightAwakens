# Stage 5E helper: compile + save the given Blueprint asset paths (used after read-only graph reads marked them dirty).
#   py la_5e_compilesave.py /Game/...BP_A /Game/...BP_B   -> FinalArt/_Reports/compilesave5e.json
import unreal, sys, json
R = []
for p in [a for a in sys.argv[1:] if a.startswith("/Game/")]:
    a = unreal.load_asset(p)
    unreal.BlueprintEditorLibrary.compile_blueprint(a)
    R.append([p, str(a.get_editor_property("status")), unreal.EditorAssetLibrary.save_asset(p, only_if_is_dirty=False)])
json.dump(R, open("C:/Users/USER/Downloads/LightAwakens/FinalArt/_Reports/compilesave5e.json", "w"), indent=1)
