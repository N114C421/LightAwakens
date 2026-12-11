# Stage 4C level-instance step (visual only). For L_Forest and L_Village:
#   * every BP_LA_Ground / BP_LA_Platform / BP_LA_MovingPlatform instance: set the new "LA Art (visual only)" variables
#     (placed instances do not pick up defaults of newly added BP variables) -> construction script re-runs and builds
#     the tiled / HD visuals. Wall_L / Wall_R get bTileVertical = True. Houses (VisualSprite set) keep their own sprite.
#   * collision boxes, transforms and gameplay variables are never written.
# Reports, per actor: collision box (world) vs. bounds of the visible tiles, instance count, placeholder visibility.
# usage: py la_4c_level_apply.py [--commit]     (dry-run by default; --commit saves both levels, ends on L_Forest)
import unreal, sys, os, json, traceback
COMMIT = "--commit" in sys.argv
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "_Reports", "level_apply_4c_out.json")
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
eal = unreal.EditorAssetLibrary
def spr(n): return eal.load_asset("/Game/LightAwakens/HD/Sprites/" + n)
GROUND = {"TileMiddle": spr("S_LA_HD_Ground_Top"), "TileHalf": spr("S_LA_HD_Ground_TopHalf"), "TileLeft": spr("S_LA_HD_Ground_EdgeL"),
          "TileRight": spr("S_LA_HD_Ground_EdgeR"), "WallTile": spr("S_LA_HD_Wall_Tile"),
          "TileLength": 128.0, "TileThickness": 64.0, "VTileLength": 128.0, "VTileThickness": 64.0, "UnitX": 64.0, "UnitZ": 64.0, "CapWidth": 64.0}
PLATFORM = {"TileMiddle": spr("S_LA_HD_Platform_M"), "TileLeft": spr("S_LA_HD_Platform_L"), "TileRight": spr("S_LA_HD_Platform_R"),
            "TileLength": 32.0, "TileThickness": 16.0, "UnitX": 64.0, "UnitZ": 16.0, "CapWidth": 16.0}
MOVING = {"UnitX": 64.0, "UnitZ": 16.0, "SpriteW": 192.0, "SpriteH": 16.0, "HDSprite": spr("S_LA_HD_MovingPlatform")}
WALLS = ("Wall_L", "Wall_R")
R = {"commit": COMMIT, "levels": {}}
def r2(v): return [round(v.x, 2), round(v.z, 2)]
def comp(a, cls, name):
    l = [c for c in a.get_components_by_class(cls) if c.get_name() == name]
    return l[0] if l else None
def measure(a):
    box = [c for c in a.get_components_by_class(unreal.BoxComponent)][0]
    e = box.get_scaled_box_extent(); bl = box.get_world_location()
    d = {"box_center": r2(bl), "box_extent": [round(e.x, 2), round(e.z, 2)], "box_top": round(bl.z + e.z, 2),
         "box_profile": str(box.get_collision_profile_name()), "box_collision": str(box.get_collision_enabled()),
         "actor_loc": r2(a.get_actor_location()), "actor_scale": r2(a.get_actor_scale3d())}
    vis = comp(a, unreal.PaperSpriteComponent, "Visual")
    d["placeholder_visible"] = vis.is_visible() if vis else None
    d["placeholder_sprite"] = vis.get_sprite().get_name() if vis and vis.get_sprite() else None
    for name, cls in (("TiledVisual", unreal.PaperGroupedSpriteComponent), ("HDVisual", unreal.PaperSpriteComponent)):
        c = comp(a, cls, name)
        if not c: continue
        d[name + "_collision"] = str(c.get_collision_enabled())
        if cls is unreal.PaperGroupedSpriteComponent:
            d["instances"] = c.get_instance_count()
            if c.get_instance_count() == 0: continue
        else:
            d["hd_visible"] = c.is_visible(); d["hd_sprite"] = c.get_sprite().get_name() if c.get_sprite() else None
            if not c.is_visible(): continue
        bo, be, _r = unreal.SystemLibrary.get_component_bounds(c)
        d["visual_extent"] = [round(be.x, 2), round(be.z, 2)]
        d["visual_minus_box_extent"] = [round(be.x - e.x, 2), round(be.z - e.z, 2)]
        d["visual_center_minus_box"] = [round(bo.x - bl.x, 2), round(bo.z - bl.z, 2)]
        d["visual_top_minus_box_top"] = round((bo.z + be.z) - (bl.z + e.z), 2)
    return d
def do_level(level):
    cur = unreal.EditorLevelLibrary.get_editor_world().get_path_name()
    if level not in cur: les.load_level("/Game/LightAwakens/Maps/" + level)
    L = []
    for a in eas.get_all_level_actors():
        cls = a.get_class().get_name()
        if cls not in ("BP_LA_Ground_C", "BP_LA_Platform_C", "BP_LA_MovingPlatform_C"): continue
        lab = a.get_actor_label()
        d = {"label": lab, "class": cls}
        if COMMIT:
            vals = GROUND if cls == "BP_LA_Ground_C" else PLATFORM if cls == "BP_LA_Platform_C" else MOVING
            for k, v in vals.items():
                a.set_editor_property(k, v)                  # PostEditChange -> construction script re-runs (visual only)
            if cls == "BP_LA_Ground_C":
                a.set_editor_property("bTileVertical", lab in WALLS)
        if cls == "BP_LA_Ground_C":
            vs = a.get_editor_property("VisualSprite"); d["house_visual_sprite"] = vs.get_name() if vs else None
            d["bTileVertical"] = a.get_editor_property("bTileVertical")
        d.update(measure(a))
        L.append(d)
    L.sort(key=lambda d: (d["class"], d["box_center"][0]))
    out = {"actors": L}
    if COMMIT: out["saved"] = les.save_current_level()
    R["levels"][level] = out
try:
    do_level("L_Forest"); do_level("L_Village")
    if "L_Forest" not in unreal.EditorLevelLibrary.get_editor_world().get_path_name():
        les.load_level("/Game/LightAwakens/Maps/L_Forest")
    R["dirty_after"] = [p.get_name() for p in unreal.EditorLoadingAndSavingUtils.get_dirty_map_packages()]
except Exception:
    R["error"] = traceback.format_exc()
json.dump(R, open(OUT, "w"), indent=1, default=str)
