# Stage 4D read-only probe: player camera setup, old background, post-process, key actor positions (L_Forest).
# Output: FinalArt/_Reports/probe4d_out.json
import unreal, os, json
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "_Reports", "probe4d_out.json")
eal = unreal.EditorAssetLibrary
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
R = {"world": unreal.EditorLevelLibrary.get_editor_world().get_path_name()}
def v(x): return [round(x.x, 2), round(x.y, 2), round(x.z, 2)]
def props(o, names):
    d = {}
    for n in names:
        try:
            val = o.get_editor_property(n)
            d[n] = v(val) if isinstance(val, (unreal.Vector, unreal.Rotator)) and hasattr(val, "x") else str(val)
        except Exception as e:
            d[n] = "ERR"
    return d
bp = eal.load_asset("/Game/LightAwakens/Blueprints/BP_LA_Player")
cdo = unreal.get_default_object(bp.generated_class())
comps = []
for c in cdo.get_components_by_class(unreal.ActorComponent):
    d = {"name": c.get_name(), "class": c.get_class().get_name()}
    if isinstance(c, unreal.SceneComponent):
        d["rel_loc"] = v(c.get_editor_property("relative_location")); d["rel_rot"] = str(c.get_editor_property("relative_rotation"))
        d["abs_loc"] = c.get_editor_property("absolute_location"); d["abs_rot"] = c.get_editor_property("absolute_rotation")
        p = c.get_attach_parent(); d["parent"] = p.get_name() if p else None
    if isinstance(c, unreal.CameraComponent):
        d.update(props(c, ["projection_mode", "ortho_width", "ortho_near_clip_plane", "ortho_far_clip_plane", "aspect_ratio", "constrain_aspect_ratio",
                           "aspect_ratio_axis_constraint", "override_aspect_ratio_axis_constraint", "auto_calculate_ortho_planes", "use_pawn_control_rotation"]))
    if isinstance(c, unreal.SpringArmComponent):
        d.update(props(c, ["target_arm_length", "enable_camera_lag", "camera_lag_speed", "do_collision_test", "inherit_pitch", "inherit_yaw", "inherit_roll", "use_pawn_control_rotation"]))
    comps.append(d)
R["player_components"] = comps
R["player_tick_group"] = str(cdo.get_editor_property("primary_actor_tick").get_editor_property("tick_group")) if hasattr(cdo, "get_editor_property") else None
acts = []
for a in eas.get_all_level_actors():
    cls = a.get_class().get_name(); lab = a.get_actor_label()
    if cls in ("PaperSpriteActor", "PostProcessVolume", "PlayerStart", "BP_LA_Goal_C", "BP_LA_Checkpoint_C", "BP_LA_DeathZone_C", "CameraActor",
               "BP_LA_Lantern_C", "BP_LA_FireSeed_C", "BP_LA_MissionManager_C", "ExponentialHeightFog", "SkyLight", "DirectionalLight", "WorldSettings") or "Background" in lab:
        d = {"label": lab, "class": cls, "loc": v(a.get_actor_location()), "scale": v(a.get_actor_scale3d()), "hidden_ed": a.is_hidden_ed(),
             "hidden_game": a.get_editor_property("hidden")}
        if cls == "PaperSpriteActor":
            sc = a.get_editor_property("render_component")
            s = sc.get_sprite(); d["sprite"] = s.get_path_name() if s else None
            d["prio"] = sc.get_editor_property("translucency_sort_priority"); d["visible"] = sc.is_visible()
            m = sc.get_material(0); d["material"] = m.get_path_name() if m else None
        if cls == "PostProcessVolume":
            ps = a.get_editor_property("settings")
            d["unbound"] = a.get_editor_property("unbound")
            d.update(props(ps, ["override_auto_exposure_method", "auto_exposure_method", "override_auto_exposure_bias", "auto_exposure_bias",
                                "override_auto_exposure_min_brightness", "auto_exposure_min_brightness", "override_auto_exposure_max_brightness", "auto_exposure_max_brightness"]))
        acts.append(d)
R["actors"] = acts
ws = unreal.EditorLevelLibrary.get_editor_world().get_world_settings()
R["kill_z"] = ws.get_editor_property("kill_z")
# project-level exposure setting
try:
    rs = unreal.get_default_object(unreal.load_class(None, "/Script/Engine.RendererSettings"))
    R["default_auto_exposure"] = str(rs.get_editor_property("default_feature_auto_exposure"))
    R["default_auto_exposure_method"] = str(rs.get_editor_property("default_feature_auto_exposure_method"))
except Exception as e:
    R["renderer_settings_err"] = str(e)
json.dump(R, open(OUT, "w"), indent=1, default=str)
