# Stage 4C read-only probe: terrain BP structure + every terrain instance in the CURRENT editor level.
#   py la_4c_probe.py            -> FinalArt/_Reports/probe4c_<Level>.json
import unreal, os, json
REP = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "_Reports")
W = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
lvl = W.get_name()
BPS = ["BP_LA_Ground", "BP_LA_Platform", "BP_LA_MovingPlatform"]
def v3(v): return [round(v.x, 3), round(v.y, 3), round(v.z, 3)]
def comp_info(c):
    d = {"name": c.get_name(), "class": c.get_class().get_name()}
    if isinstance(c, unreal.SceneComponent):
        d["rel_loc"] = v3(c.get_editor_property("relative_location")); d["rel_scale"] = v3(c.get_editor_property("relative_scale3d"))
        d["attach"] = c.get_attach_parent().get_name() if c.get_attach_parent() else None
    if isinstance(c, unreal.BoxComponent):
        d["box_extent"] = v3(c.get_editor_property("box_extent"))
        try: d["scaled_extent"] = v3(c.get_scaled_box_extent())
        except Exception: pass
        d["profile"] = str(c.get_collision_profile_name())
    if isinstance(c, unreal.PrimitiveComponent):
        d["collision"] = str(c.get_collision_enabled()); d["visible"] = c.get_editor_property("visible")
    if isinstance(c, unreal.PaperSpriteComponent):
        s = c.get_sprite(); d["sprite"] = s.get_path_name() if s else None
        d["prio"] = c.get_editor_property("translucency_sort_priority")
    if isinstance(c, unreal.PaperGroupedSpriteComponent):
        d["instances"] = c.get_instance_count()
    return d
R = {"level": lvl, "bps": {}, "actors": []}
for n in BPS:
    gc = unreal.EditorAssetLibrary.load_blueprint_class("/Game/LightAwakens/Blueprints/" + n)
    if not gc: R["bps"][n] = None; continue
    cdo = unreal.get_default_object(gc)
    bp = unreal.load_asset("/Game/LightAwakens/Blueprints/" + n)
    sds = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
    comps = []
    for h in sds.k2_gather_subobject_data_for_blueprint(bp):
        o = unreal.SubobjectDataBlueprintFunctionLibrary.get_object(unreal.SubobjectDataBlueprintFunctionLibrary.get_data(h))
        if isinstance(o, unreal.ActorComponent): comps.append(comp_info(o))
    props = {}
    for p in ("VisualSprite", "TileMiddle", "TileLeft", "TileRight", "TileLength", "TileThickness", "UnitX", "UnitZ", "CapWidth", "bTileVertical",
              "Speed", "MoveDistance", "MoveSpeed", "Distance", "Direction", "Amplitude", "Period"):
        try:
            v = cdo.get_editor_property(p); props[p] = v.get_path_name() if hasattr(v, "get_path_name") else str(v)
        except Exception: pass
    R["bps"][n] = {"components": comps, "cdo_props": props}
for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors():
    cn = a.get_class().get_name()
    if cn.replace("_C", "") not in BPS: continue
    d = {"label": a.get_actor_label(), "class": cn, "loc": v3(a.get_actor_location()), "scale": v3(a.get_actor_scale3d()),
         "comps": [comp_info(c) for c in a.get_components_by_class(unreal.ActorComponent)]}
    try: d["VisualSprite"] = (a.get_editor_property("VisualSprite").get_path_name() if a.get_editor_property("VisualSprite") else None)
    except Exception: pass
    o, e = a.get_actor_bounds(True); d["bounds_center"] = v3(o); d["bounds_extent"] = v3(e)
    R["actors"].append(d)
R["actors"].sort(key=lambda d: (d["class"], d["loc"][0]))
json.dump(R, open(os.path.join(REP, "probe4c_%s.json" % lvl), "w"), indent=1)
