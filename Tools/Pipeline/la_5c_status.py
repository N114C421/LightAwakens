# Stage 5C: compile listed BPs and report status (optionally save with arg "save"). Writes _Reports/status5c_out.json
import unreal, os, json, sys
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "_Reports", "status5c_out.json")
if os.path.exists(OUT): os.remove(OUT)
L = [a for a in sys.argv[1:] if a != "save"]
R = {}
for p in L:
    bp = unreal.load_asset(p)
    unreal.BlueprintEditorLibrary.compile_blueprint(bp)
    R[p] = str(bp.get_editor_property("status"))
    if "save" in sys.argv: R[p] += " saved=%s" % unreal.EditorAssetLibrary.save_asset(p, only_if_is_dirty=False)
R["dirty"] = [x.get_name() for x in unreal.EditorLoadingAndSavingUtils.get_dirty_content_packages()]
json.dump(R, open(OUT, "w"), indent=1)
