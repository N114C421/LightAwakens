# Self-test of the seamless tiling Construction Script on a SANDBOX copy (BP_SelfTest_TiledGround) in a SANDBOX map.
# Never touches L_Forest / L_Village / BP_LA_Ground. Writes FinalArt/_Reports/tiling_selftest.json
import unreal, os, json, traceback
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "_Reports", "tiling_selftest.json")
SB = "/Game/LightAwakens/HD_SelfTest"
R = {}
try:
    eal = unreal.EditorAssetLibrary
    dirty = [p.get_name() for p in unreal.EditorLoadingAndSavingUtils.get_dirty_map_packages() if not p.get_name().startswith(SB)]
    if dirty:
        raise RuntimeError("dirty maps open, aborting: %s" % dirty)
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    if eal.does_asset_exist(SB + "/L_SelfTest"):
        les.load_level(SB + "/L_SelfTest")
        for a in eas.get_all_level_actors():
            if a.get_actor_label().startswith("ST_"):
                eas.destroy_actor(a)
    else:
        les.new_level(SB + "/L_SelfTest")
    tiled = eal.load_blueprint_class(SB + "/BP_SelfTest_TiledGround")
    orig = eal.load_blueprint_class("/Game/LightAwakens/Blueprints/BP_LA_Ground")
    tile = eal.load_asset(SB + "/Sprites/S_LA_HD_Ground_Top")
    cap = eal.load_asset("/Game/LightAwakens/Sprites/S_LA_Ground")
    def spawn(cls, label, loc, scale, props):
        a = eas.spawn_actor_from_class(cls, unreal.Vector(*loc), unreal.Rotator(0, 0, 0))
        a.set_actor_label(label); a.set_actor_scale3d(unreal.Vector(*scale))
        for k, v in props.items():
            a.set_editor_property(k, v)
        a.set_editor_property("tags", [unreal.Name("LA_SelfTest")])   # PostEditChange -> reruns the construction script
        return a
    base = {"TileMiddle": tile, "TileLength": 128.0, "TileThickness": 64.0, "UnitX": 64.0, "UnitZ": 64.0}
    acts = [
        spawn(orig, "ST_Original_Stretched_20", (0, 0, 300), (20, 1, 1), {}),
        spawn(tiled, "ST_Tiled_20_caps", (0, 0, 0), (20, 1, 1), dict(base, TileLeft=cap, TileRight=cap, CapWidth=64.0)),
        spawn(tiled, "ST_Tiled_4.2_nocaps", (-350, 0, -300), (4.2, 1, 1), dict(base, CapWidth=0.0)),
        spawn(tiled, "ST_Tiled_Wall_1x12", (900, 0, 384), (1, 1, 12), dict(base, bTileVertical=True, TileLength=64.0, TileThickness=128.0, CapWidth=0.0)),
    ]
    R["actors"] = []
    for a in acts:
        d = {"label": a.get_actor_label(), "scale": str(a.get_actor_scale3d())}
        for c in a.get_components_by_class(unreal.ActorComponent):
            if isinstance(c, unreal.BoxComponent):
                e = c.get_scaled_box_extent(); d["collision_extent"] = [round(e.x, 2), round(e.y, 2), round(e.z, 2)]
            if isinstance(c, unreal.PaperGroupedSpriteComponent):
                try: d["instances"] = c.get_instance_count()
                except Exception as ex: d["instances"] = "n/a " + str(ex)
            if isinstance(c, unreal.PaperSpriteComponent) and c.get_name() == "Visual":
                d["visual_visible"] = c.get_editor_property("visible")
        o, e = a.get_actor_bounds(False); d["bounds_extent"] = [round(e.x, 1), round(e.z, 1)]
        R["actors"].append(d)
    unreal.EditorLevelLibrary.set_level_viewport_camera_info(unreal.Vector(300, 2600, 100), unreal.Rotator(0, 0, -90))
    R["saved_map"] = les.save_current_level()
except Exception:
    R["error"] = traceback.format_exc()
json.dump(R, open(OUT, "w", encoding="utf-8"), indent=1, default=str)
