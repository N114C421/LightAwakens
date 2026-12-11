# Stage 5: create IA_LA_Pause (+Esc mapping), BP_LA_MenuPlayerController, BP_LA_MenuGameMode, L_MainMenu.
# Idempotent: skips assets that already exist. Writes _Reports/create_core_out.json
import unreal, os, json
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "_Reports", "create_core_out.json")
eal = unreal.EditorAssetLibrary
at = unreal.AssetToolsHelpers.get_asset_tools()
R = {}
try:
    # --- Input
    IA = "/Game/LightAwakens/Input/IA_LA_Pause"
    if not eal.does_asset_exist(IA):
        eal.duplicate_asset("/Game/LightAwakens/Input/IA_LA_Restart", IA)
    ia = eal.load_asset(IA)
    ia.set_editor_property("trigger_when_paused", True)
    eal.save_asset(IA, only_if_is_dirty=False)
    R["ia"] = {"twp": ia.get_editor_property("trigger_when_paused"), "type": str(ia.get_editor_property("value_type"))}
    imc = eal.load_asset("/Game/LightAwakens/Input/IMC_LA_Default")
    maps = imc.get_editor_property("default_key_mappings").get_editor_property("mappings")
    have = any(m.get_editor_property("action") == ia for m in maps)
    if not have:
        k = unreal.Key(); k.set_editor_property("key_name", "Escape")
        imc.map_key(ia, k)
        eal.save_asset("/Game/LightAwakens/Input/IMC_LA_Default", only_if_is_dirty=False)
    maps = imc.get_editor_property("default_key_mappings").get_editor_property("mappings")
    R["imc"] = [(m.get_editor_property("action").get_name(), str(m.get_editor_property("key").get_editor_property("key_name"))) for m in maps]
    # --- Blueprints
    def mk_bp(name, parent):
        path = "/Game/LightAwakens/Blueprints/" + name
        if eal.does_asset_exist(path): return eal.load_asset(path)
        f = unreal.BlueprintFactory(); f.set_editor_property("parent_class", parent)
        return at.create_asset(name, "/Game/LightAwakens/Blueprints", unreal.Blueprint, f)
    pc = mk_bp("BP_LA_MenuPlayerController", unreal.PlayerController)
    gm = mk_bp("BP_LA_MenuGameMode", unreal.GameModeBase)
    unreal.BlueprintEditorLibrary.compile_blueprint(pc)
    unreal.BlueprintEditorLibrary.compile_blueprint(gm)
    cdo = unreal.get_default_object(gm.generated_class())
    cdo.set_editor_property("default_pawn_class", None)
    cdo.set_editor_property("player_controller_class", pc.generated_class())
    cdo2 = unreal.get_default_object(pc.generated_class())
    cdo2.set_editor_property("show_mouse_cursor", True)
    unreal.BlueprintEditorLibrary.compile_blueprint(gm)
    eal.save_asset(gm.get_path_name(), only_if_is_dirty=False)
    eal.save_asset(pc.get_path_name(), only_if_is_dirty=False)
    cdo = unreal.get_default_object(gm.generated_class())
    R["gm"] = {k: (lambda x: x.get_name() if x else None)(cdo.get_editor_property(k)) for k in ("default_pawn_class", "player_controller_class")}
    # --- Level
    MAP = "/Game/LightAwakens/Maps/L_MainMenu"
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    if not eal.does_asset_exist(MAP):
        les.new_level(MAP)
    else:
        les.load_level(MAP)
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    ws = world.get_world_settings()
    ws.set_editor_property("default_game_mode", gm.generated_class())
    les.save_current_level()
    R["map"] = world.get_path_name()
    R["map_gm"] = ws.get_editor_property("default_game_mode").get_name()
    R["actors"] = [a.get_class().get_name() for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors()]
except Exception as e:
    import traceback; R["err"] = traceback.format_exc()
json.dump(R, open(OUT, "w"), indent=1, default=str)
