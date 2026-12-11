# Stage 4D: create /Game/LightAwakens/Blueprints/BP_LA_ParallaxBackground (Actor) with three visual-only layer components
# (FarLayer / MidLayer / NearLayer = PaperGroupedSpriteComponent under the scene root). Never overwrites an existing asset.
import unreal, os, json, traceback
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "_Reports", "create_bp4d_out.json")
P = "/Game/LightAwakens/Blueprints/BP_LA_ParallaxBackground"
eal = unreal.EditorAssetLibrary
R = {}
try:
    if eal.does_asset_exist(P):
        R["status"] = "exists (not recreated)"; bp = eal.load_asset(P)
    else:
        f = unreal.BlueprintFactory(); f.set_editor_property("parent_class", unreal.Actor)
        bp = unreal.AssetToolsHelpers.get_asset_tools().create_asset("BP_LA_ParallaxBackground", "/Game/LightAwakens/Blueprints", unreal.Blueprint, f)
        R["status"] = "created"
    sds = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
    lib = unreal.SubobjectDataBlueprintFunctionLibrary
    def gather():
        hs = sds.k2_gather_subobject_data_for_blueprint(bp)
        return [(h, str(lib.get_variable_name(lib.get_data(h)))) for h in hs]
    hs = gather(); R["before"] = [n for _, n in hs]
    root = [h for h, n in hs if n in ("DefaultSceneRoot", "Root")]
    parent = root[0] if root else hs[0][0]
    for name in ("FarLayer", "MidLayer", "NearLayer"):
        if name in [n for _, n in gather()]: continue
        params = unreal.AddNewSubobjectParams(parent_handle=parent, new_class=unreal.PaperGroupedSpriteComponent, blueprint_context=bp)
        nh, fail = sds.add_new_subobject(params)
        if not lib.is_handle_valid(nh): raise RuntimeError("add failed " + name + " " + str(fail))
        sds.rename_subobject(nh, unreal.Text(name))
    R["after"] = [n for _, n in gather()]
    unreal.BlueprintEditorLibrary.compile_blueprint(bp)
    R["saved"] = eal.save_loaded_asset(bp)
except Exception:
    R["error"] = traceback.format_exc()
json.dump(R, open(OUT, "w"), indent=1, default=str)
