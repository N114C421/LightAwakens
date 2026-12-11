# Stage 4D level step, L_Forest ONLY (L_Village untouched):
#   * spawn BP_LA_ParallaxBackground "LA_ParallaxBackground" at the initial camera position (-400, 0, 160) if not present
#   * old LA_Background (PaperSpriteActor): kept, only made invisible (component visible False + actor hidden in game)
#   --revert : delete nothing; hides the parallax actor and makes LA_Background visible again
# usage: py la_4d_level_apply.py [--commit] [--revert]   (dry-run by default)
import unreal, sys, os, json, traceback
COMMIT = "--commit" in sys.argv; REVERT = "--revert" in sys.argv
ACTOR_LOC = unreal.Vector(-400.0, 0.0, 160.0)
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "_Reports", "level_apply_4d_out.json")
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
eal = unreal.EditorAssetLibrary
R = {"commit": COMMIT, "revert": REVERT}
def v(x): return [round(x.x, 2), round(x.y, 2), round(x.z, 2)]
try:
    if "L_Forest" not in unreal.EditorLevelLibrary.get_editor_world().get_path_name():
        dirty = [p.get_name() for p in unreal.EditorLoadingAndSavingUtils.get_dirty_map_packages()]
        if dirty: raise RuntimeError("dirty maps, refusing to switch level: %s" % dirty)
        les.load_level("/Game/LightAwakens/Maps/L_Forest")
    acts = eas.get_all_level_actors()
    old = [a for a in acts if a.get_actor_label() == "LA_Background"][0]
    par = [a for a in acts if a.get_class().get_name() == "BP_LA_ParallaxBackground_C"]
    R["parallax_before"] = len(par)
    if COMMIT:
        sc = old.get_editor_property("render_component")
        if REVERT:
            sc.set_visibility(True); old.set_actor_hidden_in_game(False)
            for p in par: p.set_actor_hidden_in_game(True); p.set_is_temporarily_hidden_in_editor(True)
        else:
            sc.set_visibility(False); old.set_actor_hidden_in_game(True)
            if not par:
                cls = eal.load_blueprint_class("/Game/LightAwakens/Blueprints/BP_LA_ParallaxBackground")
                a = eas.spawn_actor_from_class(cls, ACTOR_LOC)
                a.set_actor_label("LA_ParallaxBackground")
                par = [a]
            for p in par: p.set_actor_hidden_in_game(False)
    sc = old.get_editor_property("render_component")
    R["old_background"] = {"label": old.get_actor_label(), "loc": v(old.get_actor_location()), "component_visible": sc.is_visible(),
                           "hidden_in_game": old.get_editor_property("hidden"), "sprite": sc.get_sprite().get_path_name()}
    R["parallax"] = []
    for p in par:
        d = {"label": p.get_actor_label(), "loc": v(p.get_actor_location()), "hidden_in_game": p.get_editor_property("hidden")}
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
