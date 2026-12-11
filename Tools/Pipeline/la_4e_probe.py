# Stage 4E read-only probe of the CURRENT editor level (run after la_load_nosave.py L_Village).
# Dumps every actor with its sprite / box / grouped-sprite components, house + lighthouse instance variables,
# and the old placeholder sprite metrics. Output: FinalArt/_Reports/probe4e_<level>.json
import unreal, os, json
eal = unreal.EditorAssetLibrary
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
W = unreal.EditorLevelLibrary.get_editor_world()
LV = W.get_name()
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "_Reports", "probe4e_%s.json" % LV)
def v(x): return [round(x.x, 3), round(x.y, 3), round(x.z, 3)]
def sprite_info(s):
    if not s: return None
    d = {"path": s.get_path_name()}
    try:
        d["dim"] = v(s.get_editor_property("source_dimension")) if hasattr(s.get_editor_property("source_dimension"), "z") else [s.get_editor_property("source_dimension").x, s.get_editor_property("source_dimension").y]
        d["uv"] = [s.get_editor_property("source_uv").x, s.get_editor_property("source_uv").y]
        d["ppuu"] = s.get_editor_property("pixels_per_unreal_unit")
        d["pivot"] = str(s.get_editor_property("pivot_mode"))
        m = s.get_editor_property("default_material"); d["material"] = m.get_name() if m else None
        t = s.get_editor_property("source_texture"); d["texture"] = t.get_path_name() if t else None
        d["collision"] = str(s.get_editor_property("sprite_collision_domain"))
    except Exception as e: d["err"] = str(e)
    return d
R = {"level": W.get_path_name(), "actors": []}
used_sprites = {}
for a in eas.get_all_level_actors():
    cls = a.get_class().get_name()
    d = {"label": a.get_actor_label(), "class": cls, "loc": v(a.get_actor_location()), "rot": str(a.get_actor_rotation()), "scale": v(a.get_actor_scale3d()),
         "hidden_game": a.get_editor_property("hidden") if hasattr(a, "get_editor_property") else None, "comps": []}
    try:
        o, e = a.get_actor_bounds(False); d["bounds"] = {"center": v(o), "extent": v(e)}
    except Exception: pass
    for c in a.get_components_by_class(unreal.SceneComponent):
        cd = {"name": c.get_name(), "class": c.get_class().get_name(), "rel_loc": v(c.get_editor_property("relative_location")),
              "rel_scale": v(c.get_editor_property("relative_scale3d")), "world": v(c.get_world_location())}
        if isinstance(c, unreal.PrimitiveComponent):
            cd["visible"] = c.is_visible(); cd["hidden_in_game"] = c.get_editor_property("hidden_in_game")
            cd["collision"] = str(c.get_collision_enabled()); cd["profile"] = str(c.get_collision_profile_name())
            cd["prio"] = c.get_editor_property("translucency_sort_priority")
            try:
                o, e, r = unreal.SystemLibrary.get_component_bounds(c); cd["wbounds"] = {"center": v(o), "extent": v(e)}
            except Exception: pass
        if isinstance(c, unreal.PaperSpriteComponent):
            s = c.get_editor_property("source_sprite"); cd["sprite"] = s.get_path_name() if s else None
            if s: used_sprites[s.get_path_name()] = s
            m = c.get_material(0); cd["material"] = m.get_path_name() if m else None
        if isinstance(c, unreal.BoxComponent):
            cd["box_extent"] = v(c.get_editor_property("box_extent"))
        if isinstance(c, unreal.PaperGroupedSpriteComponent):
            try: cd["instances"] = c.get_instance_count()
            except Exception: pass
        d["comps"].append(cd)
    for var in ("VisualSprite", "TileMiddle", "bTileVertical", "UnitX", "UnitZ", "ClosedSprite", "OpenSprite", "CompletedSprite",
                "CompleteGlowScale", "CompleteGlowZ", "NextLevelName", "LevelTimeLimit", "StartingSeeds"):
        try:
            x = a.get_editor_property(var)
            d.setdefault("vars", {})[var] = x.get_path_name() if hasattr(x, "get_path_name") else (str(x) if x is not None else None)
            if hasattr(x, "get_path_name"): used_sprites[x.get_path_name()] = x
        except Exception: pass
    R["actors"].append(d)
R["sprites"] = {k: sprite_info(s) for k, s in used_sprites.items() if isinstance(s, unreal.PaperSprite)}
ws = W.get_world_settings(); R["kill_z"] = ws.get_editor_property("kill_z")
json.dump(R, open(OUT, "w"), indent=1, default=str)
