# Stage 4E level step, L_Village ONLY (L_Forest untouched; BP_LA_ParallaxBackground CDO untouched = forest values stay the default):
#   * spawn BP_LA_ParallaxBackground "LA_ParallaxBackground" at the initial camera position (-400, 0, 160) if not present,
#     and write the village values as PER-INSTANCE overrides (sprites, offsets, tile counts)
#   * old LA_VillageBackground / LA_VillageBackground_2 (PaperSpriteActor): kept, only made invisible
#   --revert : delete nothing; hides the parallax actor and makes the old backgrounds visible again
# usage: py la_4e_level_apply.py [--commit] [--revert] [key=value ...]   (dry-run by default)
# Layout math (camera = SideCamera world X/Z, C0 = (-400, 160) = actor location):
#   camera X  -620 .. 4730 (walls -632 / 4740)  -> delta -220 .. 5130 (mid 2455, half 2675)
#   camera Z  -180 .. 650  (pits / Platform_B jump) -> delta -340 .. 490 (mid 75, half 415)
#   Offset.x = p * 2455 ; needed half width = 1000 + p * 2675 ; needed half height (4:3) = 750 + p * 415
#   Far  p .10 : 1 x 2560 x 1.1 (half 1408 >= 1268), 1760 tall (half 880 >= 792)
#   Mid  p .35 : 3 x 2048 (half 3072 >= 1936)   (2 tiles would leave only 112 UU)
#   Near p .65 : 3 x 2048 (half 3072 >= 2739)
#   Z offsets put the village roof lines inside the start view (top of view at start = 94 + 461 = 555 at the PIE ratio)
import unreal, sys, os, json, traceback
args = [a for a in sys.argv[1:] if not a.endswith(".py")]
COMMIT = "--commit" in args; REVERT = "--revert" in args
ACTOR_LOC = unreal.Vector(-400.0, 0.0, 160.0)
OLD = ("LA_VillageBackground", "LA_VillageBackground_2")
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "_Reports", "level_apply_4e_out.json")
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
eal = unreal.EditorAssetLibrary
def spr(n): return eal.load_asset("/Game/LightAwakens/HD/Sprites/" + n)
V = unreal.Vector
VALS = {
    "FarSprite": spr("S_LA_HD_Village_BG_Far"), "FarOffset": V(246.0, -900.0, 8.0), "FarTileCount": 1, "FarScale": 1.1,
    "MidSprite": spr("S_LA_HD_Village_BG_Mid"), "MidFillSprite": spr("S_LA_HD_Village_BG_Mid_Fill"), "MidOffset": V(859.0, -700.0, 0.0), "MidTileCount": 3,
    "NearSprite": spr("S_LA_HD_Village_BG_Near"), "NearFillSprite": spr("S_LA_HD_Village_BG_Near_Fill"), "NearOffset": V(1596.0, -500.0, -110.0), "NearTileCount": 3,
}
for a in args:   # overrides: MidOffsetZ=20 NearOffsetZ=-90 MidTileCount=3 FarTintRGB=0.9 ...
    if "=" not in a: continue
    k, val = a.split("=", 1)
    if k.endswith("OffsetZ"): o = VALS[k[:-1]]; VALS[k[:-1]] = V(o.x, o.y, float(val))
    elif k.endswith("OffsetX"): o = VALS[k[:-1]]; VALS[k[:-1]] = V(float(val), o.y, o.z)
    elif k.endswith("TintRGB"): f = float(val); VALS[k[:-3]] = unreal.LinearColor(f, f, f, 1.0)
    elif k.endswith("TileCount"): VALS[k] = int(val)
    else: VALS[k] = float(val)
R = {"commit": COMMIT, "revert": REVERT}
def v(x): return [round(x.x, 2), round(x.y, 2), round(x.z, 2)]
try:
    if "L_Village" not in unreal.EditorLevelLibrary.get_editor_world().get_path_name():
        dirty = [p.get_name() for p in unreal.EditorLoadingAndSavingUtils.get_dirty_map_packages()]
        if dirty: raise RuntimeError("dirty maps, refusing to switch level: %s" % dirty)
        les.load_level("/Game/LightAwakens/Maps/L_Village")
    acts = eas.get_all_level_actors()
    olds = [a for a in acts if a.get_actor_label() in OLD]
    par = [a for a in acts if a.get_class().get_name() == "BP_LA_ParallaxBackground_C"]
    R["parallax_before"] = len(par); R["old_found"] = [a.get_actor_label() for a in olds]
    if COMMIT:
        if REVERT:
            for o in olds: o.get_editor_property("render_component").set_visibility(True); o.set_actor_hidden_in_game(False)
            for p in par: p.set_actor_hidden_in_game(True); p.set_is_temporarily_hidden_in_editor(True)
        else:
            for o in olds: o.get_editor_property("render_component").set_visibility(False); o.set_actor_hidden_in_game(True)
            if not par:
                cls = eal.load_blueprint_class("/Game/LightAwakens/Blueprints/BP_LA_ParallaxBackground")
                a = eas.spawn_actor_from_class(cls, ACTOR_LOC)
                a.set_actor_label("LA_ParallaxBackground")
                par = [a]
            for p in par:
                for k, val in VALS.items(): p.set_editor_property(k, val)
                p.set_actor_hidden_in_game(False)
    R["old_backgrounds"] = [{"label": o.get_actor_label(), "loc": v(o.get_actor_location()), "component_visible": o.get_editor_property("render_component").is_visible(),
                             "hidden_in_game": o.get_editor_property("hidden")} for o in olds]
    R["values"] = {k: (x.get_name() if hasattr(x, "get_name") else (v(x) if isinstance(x, unreal.Vector) else x)) for k, x in VALS.items()}
    R["parallax"] = []
    for p in par:
        d = {"label": p.get_actor_label(), "loc": v(p.get_actor_location()), "hidden_in_game": p.get_editor_property("hidden")}
        for k in VALS:
            x = p.get_editor_property(k); d.setdefault("readback", {})[k] = x.get_name() if hasattr(x, "get_name") else (v(x) if isinstance(x, unreal.Vector) else x)
        for c in p.get_components_by_class(unreal.PaperGroupedSpriteComponent):
            bo, be, _ = unreal.SystemLibrary.get_component_bounds(c)
            d[c.get_name()] = {"world": v(c.get_world_location()), "instances": c.get_instance_count(), "collision": str(c.get_collision_enabled()),
                               "profile": str(c.get_collision_profile_name()), "sort": c.get_editor_property("translucency_sort_priority"),
                               "bounds_x": [round(bo.x - be.x, 1), round(bo.x + be.x, 1)], "bounds_z": [round(bo.z - be.z, 1), round(bo.z + be.z, 1)]}
        R["parallax"].append(d)
    if COMMIT: R["saved"] = les.save_current_level()
    R["dirty_after"] = [p.get_name() for p in unreal.EditorLoadingAndSavingUtils.get_dirty_map_packages()]
except Exception:
    R["error"] = traceback.format_exc()
json.dump(R, open(OUT, "w"), indent=1, default=str)
