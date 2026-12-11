# Stage 4E read-only: texture settings + sprite collision / pivot / material for the village HD assets.
import unreal, os, json
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "_Reports", "texcheck4e_out.json")
eal = unreal.EditorAssetLibrary
R = {}
for n in ("Village_BG_Far", "Village_BG_Mid", "Village_BG_Near", "House_Small", "House_Tall", "Lighthouse_Closed", "Lighthouse_Open", "Lighthouse_Lit"):
    t = eal.load_asset("/Game/LightAwakens/HD/Textures/T_LA_HD_" + n)
    d = {}
    for k in ("address_x", "address_y", "filter", "mip_gen_settings", "compression_settings", "srgb", "never_stream", "lod_group"):
        try: d[k] = str(t.get_editor_property(k)).split(".")[-1].split(":")[0]
        except Exception as e: d[k] = "ERR " + str(e)
    R["T_" + n] = d
for s in ("Village_BG_Far", "Village_BG_Mid", "Village_BG_Mid_Fill", "Village_BG_Near", "Village_BG_Near_Fill",
          "House_Small", "House_Tall", "Lighthouse_Closed", "Lighthouse_Open", "Lighthouse_Lit"):
    sp = eal.load_asset("/Game/LightAwakens/HD/Sprites/S_LA_HD_" + s)
    m = sp.get_editor_property("default_material")
    R["S_" + s] = {"collision": str(sp.get_editor_property("sprite_collision_domain")), "pivot": str(sp.get_editor_property("pivot_mode")),
                   "ppuu": sp.get_editor_property("pixels_per_unreal_unit"), "material": m.get_name() if m else None}
json.dump(R, open(OUT, "w"), indent=1)
