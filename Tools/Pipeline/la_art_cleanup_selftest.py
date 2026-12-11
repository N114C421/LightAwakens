# Delete ONLY the pipeline self-test sandbox (/Game/LightAwakens/HD_SelfTest). Refuses any other path.
import unreal, os, json
SB = "/Game/LightAwakens/HD_SelfTest"
R = {}
w = unreal.EditorLevelLibrary.get_editor_world().get_path_name()
R["open_world"] = w
if w.startswith(SB):
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level("/Game/LightAwakens/Maps/L_Forest")
R["assets"] = unreal.EditorAssetLibrary.list_assets(SB, recursive=True)
R["deleted"] = unreal.EditorAssetLibrary.delete_directory(SB)
R["exists_after"] = unreal.EditorAssetLibrary.does_directory_exist(SB)
json.dump(R, open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "_Reports", "cleanup_selftest.json"), "w"), indent=1, default=str)
