# Stage 4C: visual-only terrain tiling defaults on the CDOs of BP_LA_Ground / BP_LA_Platform / BP_LA_MovingPlatform,
# then compile + save.  usage: py la_4c_terrain_defaults.py [--revert]
#   --revert : clears the HD sprite variables -> construction scripts fall back to the original placeholder Visual sprite
import unreal, sys, os, json
REVERT = "--revert" in sys.argv
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "_Reports", "terrain_defaults_out.json")
eal = unreal.EditorAssetLibrary
def spr(n): return None if REVERT else eal.load_asset("/Game/LightAwakens/HD/Sprites/" + n)
PLAN = {
    "BP_LA_Ground": {"TileMiddle": spr("S_LA_HD_Ground_Top"), "TileHalf": spr("S_LA_HD_Ground_TopHalf"), "TileLeft": spr("S_LA_HD_Ground_EdgeL"),
                     "TileRight": spr("S_LA_HD_Ground_EdgeR"), "WallTile": spr("S_LA_HD_Wall_Tile"), "bTileVertical": False,
                     "TileLength": 128.0, "TileThickness": 64.0, "VTileLength": 128.0, "VTileThickness": 64.0,
                     "UnitX": 64.0, "UnitZ": 64.0, "CapWidth": 64.0},          # Unit = unscaled collision box size (extent 32 x 32)
    "BP_LA_Platform": {"TileMiddle": spr("S_LA_HD_Platform_M"), "TileLeft": spr("S_LA_HD_Platform_L"), "TileRight": spr("S_LA_HD_Platform_R"),
                       "TileLength": 32.0, "TileThickness": 16.0, "UnitX": 64.0, "UnitZ": 16.0, "CapWidth": 16.0},   # box extent 32 x 8
    "BP_LA_MovingPlatform": {"HDSprite": spr("S_LA_HD_MovingPlatform"), "UnitX": 64.0, "UnitZ": 16.0, "SpriteW": 192.0, "SpriteH": 16.0},
}
R = {"revert": REVERT}
for n, vals in PLAN.items():
    P = "/Game/LightAwakens/Blueprints/" + n
    bp = eal.load_asset(P)
    cdo = unreal.get_default_object(bp.generated_class())
    for k, v in vals.items():
        cdo.set_editor_property(k, v)
    unreal.BlueprintEditorLibrary.compile_blueprint(bp)
    saved = eal.save_asset(P, only_if_is_dirty=False)
    cdo = unreal.get_default_object(bp.generated_class())
    rb = {}
    for k in vals:
        v = cdo.get_editor_property(k)
        rb[k] = v.get_name() if hasattr(v, "get_name") else v
    R[n] = {"saved": saved, "readback": rb}
json.dump(R, open(OUT, "w"), indent=1, default=str)
