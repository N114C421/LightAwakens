# Read-only: CompleteGlow / Door state of BP_LA_Goal instances in the CURRENT editor level vs the BP template.
import unreal, os, json
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "_Reports", "probe_goal_out.json")
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
R = {"level": unreal.EditorLevelLibrary.get_editor_world().get_path_name(), "actors": []}
def comp_info(c):
    s = c.get_editor_property("source_sprite")
    return {"sprite": s.get_path_name() if s else None, "visible": c.get_editor_property("visible"),
            "hidden_in_game": c.get_editor_property("hidden_in_game"), "rel_loc": str(c.get_editor_property("relative_location")),
            "rel_scale": str(c.get_editor_property("relative_scale3d")), "prio": c.get_editor_property("translucency_sort_priority")}
for t in ("Door", "CompleteGlow"):
    o = unreal.find_object(None, "/Game/LightAwakens/Blueprints/BP_LA_Goal.BP_LA_Goal_C:%s_GEN_VARIABLE" % t)
    R["template_" + t] = comp_info(o) if o else None
for a in eas.get_all_level_actors():
    if a.get_class().get_name() != "BP_LA_Goal_C": continue
    d = {"label": a.get_actor_label()}
    for c in a.get_components_by_class(unreal.PaperSpriteComponent): d[c.get_name()] = comp_info(c)
    for v in ("ClosedSprite", "OpenSprite", "CompletedSprite", "CompleteGlowScale", "CompleteGlowZ"):
        x = a.get_editor_property(v); d[v] = x.get_path_name() if hasattr(x, "get_path_name") else x
    R["actors"].append(d)
json.dump(R, open(OUT, "w"), indent=1, default=str)
