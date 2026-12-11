# Stage 4D: CDO defaults of BP_LA_ParallaxBackground (forest values; L_Village can override per instance later), compile, save.
# Layout math (camera = SideCamera world X/Z; reference = initial camera C0, the actor is placed at C0):
#   camera X range (player capsule range, LevelLayout 2.1) -618 .. 3754  -> delta from C0x=-400: -218 .. 4154 (mid 1968, half 2186)
#   camera Z range ~ -260 .. 840                                          -> delta from C0z=160 : -420 .. 680  (mid 130, half 550)
#   layer position relative to camera = Offset - p * delta  -> Offset.x = p * 1968 keeps every layer centred over the route
#   needed half width  = 1000 (ortho 2000) + p * 2186 ; needed half height (4:3) = 750 + p * 550
#   Far  p .10 : 1 x 2560 x 1.1 = 2816 wide (half 1408 >= 1219), 1600 x 1.1 = 1760 tall (half 880 >= 805)
#   Mid  p .35 : 2 x 2048 = 4096 (half 2048 >= 1765) ; top 256 rows transparent, bottom extended by a 1200 UU fill band
#   Near p .65 : 3 x 2048 = 6144 (half 3072 >= 2421) ; top 119 rows transparent, bottom extended by a 1200 UU fill band
import unreal, os, json, sys
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "_Reports", "parallax_defaults_out.json")
eal = unreal.EditorAssetLibrary
P = "/Game/LightAwakens/Blueprints/BP_LA_ParallaxBackground"
def spr(n): return eal.load_asset("/Game/LightAwakens/HD/Sprites/" + n)
V = unreal.Vector
W = unreal.LinearColor(1.0, 1.0, 1.0, 1.0)
VALS = {
    "bParallaxEnabled": True,
    "FarSprite": spr("S_LA_HD_Forest_BG_Far"), "FarFillSprite": None, "FarRatio": 0.10, "FarTileWidth": 2560.0, "FarTileHeight": 1600.0,
    "FarScale": 1.1, "FarFillHeight": 0.0, "FarOffset": V(197.0, -900.0, 13.0), "FarTileCount": 1, "FarSortPriority": -50, "FarTint": W,
    "MidSprite": spr("S_LA_HD_Forest_BG_Mid"), "MidFillSprite": spr("S_LA_HD_Forest_BG_Mid_Fill"), "MidRatio": 0.35, "MidTileWidth": 2048.0,
    "MidTileHeight": 1024.0, "MidScale": 1.0, "MidFillHeight": 1200.0, "MidOffset": V(689.0, -700.0, 91.0), "MidTileCount": 2, "MidSortPriority": -40, "MidTint": W,
    "NearSprite": spr("S_LA_HD_Forest_BG_Near"), "NearFillSprite": spr("S_LA_HD_Forest_BG_Near_Fill"), "NearRatio": 0.65, "NearTileWidth": 2048.0,
    "NearTileHeight": 1024.0, "NearScale": 1.0, "NearFillHeight": 1200.0, "NearOffset": V(1279.0, -500.0, 13.0), "NearTileCount": 3, "NearSortPriority": -30, "NearTint": W,
}
# optional overrides: key=value pairs for floats/ints (e.g. MidOffsetZ=120 FarTintRGB=0.8)
for a in sys.argv[1:]:
    if "=" not in a or a.endswith(".py"): continue
    k, v = a.split("=", 1)
    if k.endswith("OffsetZ"): o = VALS[k[:-1]]; VALS[k[:-1]] = V(o.x, o.y, float(v))
    elif k.endswith("TintRGB"): f = float(v); VALS[k[:-3]] = unreal.LinearColor(f, f, f, 1.0)
    elif isinstance(VALS.get(k), int) and not isinstance(VALS.get(k), bool): VALS[k] = int(v)
    else: VALS[k] = float(v)
bp = eal.load_asset(P)
cdo = unreal.get_default_object(bp.generated_class())
for k, v in VALS.items():
    cdo.set_editor_property(k, v)
unreal.BlueprintEditorLibrary.compile_blueprint(bp)
saved = eal.save_asset(P, only_if_is_dirty=False)
cdo = unreal.get_default_object(bp.generated_class())
rb = {}
for k in VALS:
    x = cdo.get_editor_property(k)
    rb[k] = x.get_name() if hasattr(x, "get_name") else ([round(x.x, 2), round(x.y, 2), round(x.z, 2)] if isinstance(x, unreal.Vector) else
                                                         ([x.r, x.g, x.b] if isinstance(x, unreal.LinearColor) else x))
json.dump({"saved": saved, "readback": rb}, open(OUT, "w"), indent=1, default=str)
