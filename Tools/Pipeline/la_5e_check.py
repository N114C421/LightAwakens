# Stage 5E copy: output renamed only (check5e_out.json).
# Stage 5D copy: output renamed only (check5d_out.json).
# Stage 6A read-only check: audio volumes/looping/sound class + packaging & map settings -> _Reports/check5e_out.json
import unreal, json
out = {"audio": {}, "packaging": {}, "maps": {}, "general": {}}
for n in ["BGM/BGM_LA_Menu","BGM/BGM_LA_Forest","BGM/BGM_LA_Village"] + ["SFX/SFX_LA_" + s for s in
          ["Collect","Lantern","Checkpoint","Jump","Death","Gate","Warning","Victory","Failure","UI_Click"]]:
    a = unreal.load_asset("/Game/LightAwakens/Audio/" + n)
    if a is None: out["audio"][n] = "LOAD FAILED"; continue
    sc = a.get_editor_property("sound_class_object")
    out["audio"][n] = {"volume": round(a.get_editor_property("volume"), 3), "looping": a.get_editor_property("looping"),
                       "class": sc.get_name() if sc else None}
P = unreal.find_object(None, "/Script/DeveloperToolSettings.Default__ProjectPackagingSettings")
out["packaging"]["_obj"] = str(P)
for k in ["build_configuration", "full_rebuild", "for_distribution", "include_debug_files", "include_prerequisites", "use_pak_file",
          "use_io_store", "use_zen_store", "cook_all", "cook_maps_only", "maps_to_cook", "directories_to_always_cook", "staging_directory",
          "share_material_shader_code", "compressed", "generate_chunks", "skip_editor_content", "include_crash_reporter"]:
    try:
        v = P.get_editor_property(k); out["packaging"][k] = str(v)
    except Exception as e:
        out["packaging"][k] = "ERR " + str(e)[:80]
G = unreal.find_object(None, "/Script/EngineSettings.Default__GameMapsSettings")
for k in ["game_default_map", "editor_startup_map", "global_default_game_mode", "transition_map"]:
    try: out["maps"][k] = str(G.get_editor_property(k))
    except Exception as e: out["maps"][k] = "ERR " + str(e)[:80]
S = unreal.find_object(None, "/Script/EngineSettings.Default__GeneralProjectSettings")
for k in ["project_name", "project_displayed_title", "company_name", "project_version", "description"]:
    try: out["general"][k] = str(S.get_editor_property(k))
    except Exception as e: out["general"][k] = "ERR " + str(e)[:80]
json.dump(out, open("C:/Users/USER/Downloads/LightAwakens/FinalArt/_Reports/check5e_out.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)
