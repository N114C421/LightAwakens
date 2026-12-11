# Add a component to a Blueprint's component tree (used by the tiling step and its self-test).
# usage: py la_art_bp_component.py <BlueprintPath> <ComponentName> <ComponentClass> [--duplicate_from=<BlueprintPath>]
# example: py la_art_bp_component.py /Game/LightAwakens/HD_SelfTest/BP_SelfTest_TiledGround TiledVisual PaperGroupedSpriteComponent --duplicate_from=/Game/LightAwakens/Blueprints/BP_LA_Ground
import unreal, sys, os, json, traceback
args = [a for a in sys.argv[1:] if not a.endswith(".py")]
opts = dict(a[2:].split("=", 1) for a in args if a.startswith("--") and "=" in a)
pos = [a for a in args if not a.startswith("--")]
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "_Reports", "bp_component_out.json")
R = {"args": pos, "opts": opts}
try:
    bp_path, comp_name, comp_class = pos[0], pos[1], pos[2]
    eal = unreal.EditorAssetLibrary
    src = opts.get("duplicate_from")
    if src:
        if "/HD" not in bp_path:
            raise RuntimeError("duplicates are only allowed into an HD folder")
        if not eal.does_asset_exist(bp_path):
            eal.duplicate_asset(src, bp_path)
        R["duplicated"] = True
    bp = eal.load_asset(bp_path)
    sds = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
    handles = sds.k2_gather_subobject_data_for_blueprint(bp)
    names = []
    for h in handles:
        d = unreal.SubobjectDataBlueprintFunctionLibrary.get_data(h)
        names.append(str(unreal.SubobjectDataBlueprintFunctionLibrary.get_variable_name(d)))
    R["existing"] = names
    if comp_name in names:
        R["status"] = "exists"
    else:
        params = unreal.AddNewSubobjectParams(parent_handle=handles[0], new_class=getattr(unreal, comp_class), blueprint_context=bp)
        new_handle, fail = sds.add_new_subobject(params)
        if not unreal.SubobjectDataBlueprintFunctionLibrary.is_handle_valid(new_handle):
            raise RuntimeError("add_new_subobject failed: %s" % fail)
        sds.rename_subobject(new_handle, unreal.Text(comp_name))
        R["status"] = "added"
    unreal.BlueprintEditorLibrary.compile_blueprint(bp)
    R["saved"] = eal.save_loaded_asset(bp)
except Exception:
    R["error"] = traceback.format_exc()
json.dump(R, open(OUT, "w", encoding="utf-8"), indent=1, default=str)
