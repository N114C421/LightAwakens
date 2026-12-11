# Stage 4B: BP_LA_DeathZone visual-only tiling defaults (CDO), compile, save. usage: py la_4b_deathzone_defaults.py [--revert]
import unreal, sys, os, json
REVERT = "--revert" in sys.argv
P = "/Game/LightAwakens/Blueprints/BP_LA_DeathZone"
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "_Reports", "deathzone_defaults_out.json")
bp = unreal.EditorAssetLibrary.load_asset(P)
cdo = unreal.get_default_object(bp.generated_class())
tile = None if REVERT else unreal.EditorAssetLibrary.load_asset("/Game/LightAwakens/HD/Sprites/S_LA_HD_Spikes_Unit")
cdo.set_editor_property("SpikeTile", tile)
cdo.set_editor_property("SpikeUnitWidth", 64.0)   # unscaled KillBox width (extent 32 x 2) = old spike sprite width
cdo.set_editor_property("SpikeTileWidth", 16.0)   # one 32 px spike period at PPUU 2
unreal.BlueprintEditorLibrary.compile_blueprint(bp)
saved = unreal.EditorAssetLibrary.save_asset(P, only_if_is_dirty=False)
cdo = unreal.get_default_object(bp.generated_class())
t = cdo.get_editor_property("SpikeTile")
json.dump({"saved": saved, "SpikeTile": t.get_path_name() if t else None, "SpikeUnitWidth": cdo.get_editor_property("SpikeUnitWidth"),
           "SpikeTileWidth": cdo.get_editor_property("SpikeTileWidth")}, open(OUT, "w"), indent=1)
