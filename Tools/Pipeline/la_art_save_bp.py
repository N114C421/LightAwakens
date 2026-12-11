# Force-save Blueprints (after MCP pin edits) and report dirty state. usage: py la_art_save_bp.py BP_LA_Player [...]
import unreal, sys, os, json
names = [a for a in sys.argv[1:] if not a.endswith(".py")]
R = {}
for n in names:
    p = "/Game/LightAwakens/Blueprints/" + n
    bp = unreal.EditorAssetLibrary.load_asset(p)
    pkg = bp.get_outermost()
    R[n] = {"dirty_before": pkg.is_dirty() if hasattr(pkg, "is_dirty") else "n/a"}
    unreal.BlueprintEditorLibrary.compile_blueprint(bp)
    R[n]["saved"] = unreal.EditorAssetLibrary.save_asset(p, only_if_is_dirty=False)
json.dump(R, open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "_Reports", "save_bp_out.json"), "w"), indent=1, default=str)
