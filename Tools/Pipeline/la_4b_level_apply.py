# Stage 4B level-instance step (visual only). For L_Forest and L_Village:
#   * every BP_LA_DeathZone: set SpikeTile / SpikeUnitWidth / SpikeTileWidth (placed instances do not pick up defaults of
#     newly added BP variables) -> construction script tiles the spikes; KillBox untouched.
#   * L_Forest LA_Goal: CompleteGlow instance was out of sync with the BP template (no sprite, visible) -> HD glow, hidden
#     (OnCompleted shows it at scale 6 / Z 60 as designed). Lighthouse (L_Village) is NOT touched.
# usage: py la_4b_level_apply.py [--commit]     (dry-run by default; --commit saves both levels, ends on L_Forest)
import unreal, sys, os, json, traceback
COMMIT = "--commit" in sys.argv
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "_Reports", "level_apply_out.json")
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
eal = unreal.EditorAssetLibrary
TILE = eal.load_asset("/Game/LightAwakens/HD/Sprites/S_LA_HD_Spikes_Unit")
GLOW = eal.load_asset("/Game/LightAwakens/HD/Sprites/S_LA_HD_Glow")
R = {"commit": COMMIT, "levels": {}}
def nm(o): return o.get_path_name().split(".")[-1] if o else None
def do_level(level):
    cur = unreal.EditorLevelLibrary.get_editor_world().get_path_name()
    if level not in cur: les.load_level("/Game/LightAwakens/Maps/" + level)
    L = {"deathzones": [], "goal": []}
    for a in eas.get_all_level_actors():
        cls = a.get_class().get_name()
        if cls == "BP_LA_DeathZone_C":
            d = {"label": a.get_actor_label(), "scale_x": a.get_actor_scale3d().x, "before_tile": nm(a.get_editor_property("SpikeTile"))}
            if COMMIT:
                a.set_editor_property("SpikeUnitWidth", 64.0); a.set_editor_property("SpikeTileWidth", 16.0)
                a.set_editor_property("SpikeTile", TILE)          # PostEditChange -> construction script re-runs
            g = [c for c in a.get_components_by_class(unreal.PaperGroupedSpriteComponent) if c.get_name() == "SpikesTiled"]
            k = a.get_editor_property("KillBox") if False else [c for c in a.get_components_by_class(unreal.BoxComponent)][0]
            ext = k.get_scaled_box_extent()
            d.update({"after_tile": nm(a.get_editor_property("SpikeTile")), "instances": g[0].get_instance_count() if g else None,
                      "old_spikes_visible": [c for c in a.get_components_by_class(unreal.PaperSpriteComponent) if c.get_name() == "Spikes"][0].is_visible(),
                      "killbox_extent": [ext.x, ext.y, ext.z]})
            if g and g[0].get_instance_count() > 0:
                bo, be, _r = unreal.SystemLibrary.get_component_bounds(g[0])
                d["tiled_bounds_extent"] = [round(be.x, 2), round(be.z, 2)]
                d["tiled_bounds_origin_minus_killbox"] = [round(bo.x - k.get_world_location().x, 2), round(bo.z - k.get_world_location().z, 2)]
            L["deathzones"].append(d)
        elif cls == "BP_LA_Goal_C":
            glow = [c for c in a.get_components_by_class(unreal.PaperSpriteComponent) if c.get_name() == "CompleteGlow"][0]
            g = {"label": a.get_actor_label(), "glow_before": nm(glow.get_editor_property("source_sprite")), "glow_visible_before": glow.get_editor_property("visible")}
            if COMMIT and level == "L_Forest" and a.get_actor_label() == "LA_Goal":
                glow.set_editor_property("source_sprite", GLOW)
                glow.set_editor_property("visible", False)
                g["fixed"] = True
            g.update({"glow_after": nm(glow.get_editor_property("source_sprite")), "glow_visible_after": glow.get_editor_property("visible")})
            L["goal"].append(g)
    if COMMIT: L["saved"] = les.save_current_level()
    R["levels"][level] = L
try:
    do_level("L_Forest"); do_level("L_Village")
    if COMMIT or "L_Forest" not in unreal.EditorLevelLibrary.get_editor_world().get_path_name():
        les.load_level("/Game/LightAwakens/Maps/L_Forest")
    R["dirty_after"] = [p.get_name() for p in unreal.EditorLoadingAndSavingUtils.get_dirty_map_packages()]
except Exception:
    R["error"] = traceback.format_exc()
json.dump(R, open(OUT, "w"), indent=1, default=str)
