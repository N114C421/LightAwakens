# Stage 4A follow-up: set BP_LA_Player Sprite component scale / relative Z (CDO template), compile, save, read back.
# usage: py la_4a_player_scale.py <scale> <relZ>      e.g. 2.5 16   (revert: 2 0)
import unreal, sys, os, json
args = [a for a in sys.argv[1:] if not a.endswith(".py")]
SC, Z = float(args[0]), float(args[1])
P = "/Game/LightAwakens/Blueprints/BP_LA_Player"
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "_Reports", "player_scale_out.json")
bp = unreal.EditorAssetLibrary.load_asset(P)
def spr():
    return unreal.get_default_object(bp.generated_class()).get_editor_property("sprite")
s = spr(); R = {"before": {"scale": str(s.get_editor_property("relative_scale3d")), "loc": str(s.get_editor_property("relative_location"))}}
s.set_editor_property("relative_scale3d", unreal.Vector(SC, SC, SC))
s.set_editor_property("relative_location", unreal.Vector(0, 0, Z))
unreal.BlueprintEditorLibrary.compile_blueprint(bp)
R["saved"] = unreal.EditorAssetLibrary.save_asset(P, only_if_is_dirty=False)
s = spr()
cdo = unreal.get_default_object(bp.generated_class())
cap = cdo.get_editor_property("capsule_component")
R["after"] = {"scale": str(s.get_editor_property("relative_scale3d")), "loc": str(s.get_editor_property("relative_location")),
              "flipbook": s.get_flipbook().get_name() if s.get_flipbook() else None,
              "capsule": [cap.get_unscaled_capsule_radius(), cap.get_unscaled_capsule_half_height()]}
json.dump(R, open(OUT, "w"), indent=1)
