# Stage 4D read-only: texture address / mip / NPOT info + sprite collision for the forest backgrounds.
import unreal, os, json
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "_Reports", "texcheck4d_out.json")
eal = unreal.EditorAssetLibrary
R = {}
for n in ("Far", "Mid", "Near"):
    t = eal.load_asset("/Game/LightAwakens/HD/Textures/T_LA_HD_Forest_BG_" + n)
    d = {}
    for k in ("address_x", "address_y", "filter", "mip_gen_settings", "power_of_two_mode", "compression_settings", "srgb", "never_stream", "lod_group"):
        try: d[k] = str(t.get_editor_property(k))
        except Exception as e: d[k] = "ERR " + str(e)
    for fn in ("get_num_mips", "blueprint_get_num_mips"):
        if hasattr(t, fn):
            try: d[fn] = getattr(t, fn)()
            except Exception as e: d[fn] = "ERR " + str(e)
    try:
        d["resource_size_kb"] = unreal.SystemLibrary.get_object_name(t)  # placeholder (object exists)
    except Exception: pass
    R["T_" + n] = d
for s in ("Far", "Mid", "Mid_Fill", "Near", "Near_Fill"):
    sp = eal.load_asset("/Game/LightAwakens/HD/Sprites/S_LA_HD_Forest_BG_" + s)
    R["S_" + s] = {"collision": str(sp.get_editor_property("sprite_collision_domain")), "ppuu": sp.get_editor_property("pixels_per_unreal_unit"),
                   "material": sp.get_editor_property("default_material").get_name()}
json.dump(R, open(OUT, "w"), indent=1, default=str)
