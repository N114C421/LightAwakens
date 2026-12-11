# Stage 5 read-only probe: engine fonts (CJK fallback), HD sprite/texture names, input assets, level game modes, play settings.
import unreal, os, json
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "_Reports", "probe5_out.json")
eal = unreal.EditorAssetLibrary
R = {}
R["engine_fonts"] = [p for p in eal.list_assets("/Engine/EngineFonts", recursive=True, include_folder=False)]
def font_info(path):
    f = eal.load_asset(path)
    if f is None: return None
    d = {"class": f.get_class().get_name()}
    try:
        d["cache_type"] = str(f.get_editor_property("font_cache_type"))
        cf = f.get_editor_property("composite_font")
        def tf(t):
            return [{"name": str(e.get_editor_property("name")), "face": (e.get_editor_property("font").get_editor_property("font_face_asset").get_path_name()
                     if e.get_editor_property("font").get_editor_property("font_face_asset") else str(e.get_editor_property("font").get_editor_property("font_filename")))}
                    for e in t.get_editor_property("fonts")]
        d["default"] = tf(cf.get_editor_property("default_typeface"))
        d["fallback"] = tf(cf.get_editor_property("fallback_typeface").get_editor_property("typeface"))
        d["subtypefaces"] = len(cf.get_editor_property("sub_typefaces"))
    except Exception as e: d["err"] = str(e)
    return d
R["roboto"] = font_info("/Engine/EngineFonts/Roboto")
R["hd_sprites"] = sorted([p.split("/")[-1].split(".")[0] for p in eal.list_assets("/Game/LightAwakens/HD/Sprites", recursive=False)])
R["hd_textures"] = sorted([p.split("/")[-1].split(".")[0] for p in eal.list_assets("/Game/LightAwakens/HD/Textures", recursive=False)])
R["input"] = sorted(eal.list_assets("/Game/LightAwakens/Input", recursive=False))
imc = eal.load_asset("/Game/LightAwakens/Input/IMC_LA_Default")
try:
    R["imc"] = [(m.get_editor_property("action").get_name(), str(m.get_editor_property("key").get_editor_property("key_name"))) for m in imc.get_editor_property("default_key_mappings").get_editor_property("mappings")]
except Exception as e:
    try: R["imc"] = [(m.action.get_name(), str(m.key)) for m in imc.get_editor_property("mappings")]
    except Exception as e2: R["imc_err"] = str(e) + " | " + str(e2)
for ia in ("IA_LA_Restart", "IA_LA_Move"):
    a = eal.load_asset("/Game/LightAwakens/Input/" + ia)
    try: R[ia] = {"trigger_when_paused": a.get_editor_property("trigger_when_paused"), "value_type": str(a.get_editor_property("value_type"))}
    except Exception as e: R[ia] = str(e)
lps = unreal.find_object(None, "/Script/UnrealEd.Default__LevelEditorPlaySettings")
for k in ("new_window_width", "new_window_height", "center_new_window", "new_window_position"):
    try: R["play_" + k] = str(lps.get_editor_property(k))
    except Exception as e: R["play_" + k] = "ERR " + str(e)
gm = eal.load_asset("/Game/LightAwakens/Blueprints/BP_LA_GameMode")
cdo = unreal.get_default_object(gm.generated_class())
R["gamemode"] = {k: (lambda x: x.get_name() if x else None)(cdo.get_editor_property(k)) for k in ("default_pawn_class", "player_controller_class", "hud_class")}
json.dump(R, open(OUT, "w"), indent=1, default=str)
