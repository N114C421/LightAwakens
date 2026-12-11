# Read-only: editor world, dirty packages, player BP sprite scale/Z. Writes _Reports/status_out.json
import unreal, os, json
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "_Reports", "status_out.json")
ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
R = {"editor_world": ues.get_editor_world().get_path_name(),
     "game_world": (ues.get_game_world().get_path_name() if ues.get_game_world() else None),
     "dirty_maps": [p.get_name() for p in unreal.EditorLoadingAndSavingUtils.get_dirty_map_packages()],
     "dirty_content": [p.get_name() for p in unreal.EditorLoadingAndSavingUtils.get_dirty_content_packages()]}
cdo = unreal.get_default_object(unreal.load_class(None, "/Game/LightAwakens/Blueprints/BP_LA_Player.BP_LA_Player_C"))
try:
    sub = unreal.SubobjectDataSubsystem.get() if hasattr(unreal.SubobjectDataSubsystem, "get") else unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
    bp = unreal.load_asset("/Game/LightAwakens/Blueprints/BP_LA_Player")
    for h in sub.k2_gather_subobject_data_for_blueprint(bp):
        o = unreal.SubobjectDataBlueprintFunctionLibrary.get_object(unreal.SubobjectDataBlueprintFunctionLibrary.get_data(h))
        if isinstance(o, unreal.PaperFlipbookComponent):
            R["player_sprite"] = {"name": o.get_name(), "scale": str(o.get_editor_property("relative_scale3d")), "loc": str(o.get_editor_property("relative_location"))}
except Exception as e:
    R["player_err"] = str(e)
json.dump(R, open(OUT, "w"), indent=1)
