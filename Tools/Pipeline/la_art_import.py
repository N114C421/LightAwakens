# LightAwakens HD art importer (Unreal Editor Python).
# Run in the editor Cmd console:
#   py "C:/Users/USER/Downloads/LightAwakens/FinalArt/_Pipeline/la_art_import.py" Player_Idle Lantern_Off ...   (ids from art_assets.json; "all" = every processed PNG found)
# Options:
#   --root=/Game/LightAwakens/HD      Unreal destination root (default from config). Must contain "HD".
#   --processed=<dir>                 folder with preprocessed PNGs (default FinalArt/_Processed)
#   --report=<file>                   report path (default FinalArt/_Reports/import_report.json)
# What it does (new HD assets only; placeholder assets are never written):
#   - imports <texture>.png as Texture2D with smooth filtering (trilinear + mipmaps, no pixel-art nearest filter)
#   - creates/updates PaperSprite(s): PPUU / Center pivot / no sprite collision / material from config
#   - sheets: one texture, one sprite per frame (source UV), plus a PaperFlipbook with the configured FPS
#   - writes FinalArt/_Reports/import_report.json with read-back verification
import unreal, os, sys, json, traceback

HERE = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else "C:/Users/USER/Downloads/LightAwakens/FinalArt/_Pipeline"
FINALART = os.path.dirname(HERE)
CFG = json.load(open(os.path.join(HERE, "art_assets.json"), encoding="utf-8"))
args = [a for a in sys.argv[1:] if not a.endswith(".py")]
opts = dict(a[2:].split("=", 1) for a in args if a.startswith("--") and "=" in a)
ids = [a for a in args if not a.startswith("--")]
ROOT = opts.get("root", CFG["unreal_root"]).rstrip("/")
PROCESSED = opts.get("processed", os.path.join(FINALART, "_Processed"))
REPORT = opts.get("report", os.path.join(FINALART, "_Reports", "import_report.json"))

eal = unreal.EditorAssetLibrary
at = unreal.AssetToolsHelpers.get_asset_tools()
MATERIALS = {
    "masked": "/Paper2D/MaskedUnlitSpriteMaterial.MaskedUnlitSpriteMaterial",
    "translucent": "/Paper2D/TranslucentUnlitSpriteMaterial.TranslucentUnlitSpriteMaterial",
    "opaque": "/Paper2D/OpaqueUnlitSpriteMaterial.OpaqueUnlitSpriteMaterial",
}

def guard(path):
    # hard safety rule: only ever write inside the HD root and only HD-named assets
    if not path.startswith(ROOT + "/") or "HD" not in ROOT or "_HD_" not in path.rsplit("/", 1)[-1]:
        raise RuntimeError("refusing to write non-HD asset: " + path)
    return path

def import_texture(a, png):
    folder = ROOT + "/Textures"
    path = guard(folder + "/" + a["texture"])
    t = unreal.AssetImportTask()
    for k, v in (("filename", png), ("destination_path", folder), ("destination_name", a["texture"]),
                 ("automated", True), ("replace_existing", True), ("save", False)):
        t.set_editor_property(k, v)
    at.import_asset_tasks([t])
    tex = eal.load_asset(path)
    if not isinstance(tex, unreal.Texture2D):
        raise RuntimeError("texture import failed: " + png)
    is_bg = a["kind"] == "background" or a["category"] == "Backgrounds"
    tex.set_editor_property("srgb", True)
    tex.set_editor_property("filter", unreal.TextureFilter.TF_TRILINEAR)          # smooth (was TF_NEAREST for pixel art)
    tex.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_WORLD)  # was TEXTUREGROUP_PIXELS2D
    tex.set_editor_property("mip_gen_settings", unreal.TextureMipGenSettings.TMGS_FROM_TEXTURE_GROUP)
    tex.set_editor_property("compression_settings",
                            unreal.TextureCompressionSettings.TC_DEFAULT if is_bg else unreal.TextureCompressionSettings.TC_BC7)
    tex.set_editor_property("never_stream", not is_bg)
    W, C = unreal.TextureAddress.TA_WRAP, unreal.TextureAddress.TA_CLAMP
    mode = a.get("address", "clamp")   # "wrap" = both axes, "wrap_x" = X wrap / Y clamp (horizontal parallax strips), else clamp
    tex.set_editor_property("address_x", W if mode in ("wrap", "wrap_x") else C)
    tex.set_editor_property("address_y", W if mode == "wrap" else C)
    eal.save_loaded_asset(tex)
    return tex

def get_or_create(path, cls, factory):
    guard(path)
    if eal.does_asset_exist(path):
        return eal.load_asset(path)
    folder, name = path.rsplit("/", 1)
    return at.create_asset(name, folder, cls, factory)

def make_sprite(path, tex, uv, dim, a):
    s = get_or_create(path, unreal.PaperSprite, unreal.PaperSpriteFactory())
    s.set_editor_property("source_texture", tex)
    s.set_editor_property("source_uv", unreal.Vector2D(uv[0], uv[1]))
    s.set_editor_property("source_dimension", unreal.Vector2D(dim[0], dim[1]))
    s.set_editor_property("pixels_per_unreal_unit", float(a["ppuu"]))
    s.set_editor_property("pivot_mode", unreal.SpritePivotMode.CENTER_CENTER)
    s.set_editor_property("sprite_collision_domain", unreal.SpriteCollisionMode.NONE)
    mat = eal.load_asset(MATERIALS.get(a.get("material", "masked"), MATERIALS["masked"])) or eal.load_asset(MATERIALS["masked"])
    s.set_editor_property("default_material", mat)
    eal.save_loaded_asset(s)
    return s

def make_flipbook(path, sprites, fps, a=None):
    fb = get_or_create(path, unreal.PaperFlipbook, unreal.PaperFlipbookFactory())
    keys = []
    for sp in sprites:
        k = unreal.PaperFlipbookKeyFrame()
        k.set_editor_property("sprite", sp)
        k.set_editor_property("frame_run", 1)
        keys.append(k)
    fb.set_editor_property("key_frames", keys)
    fb.set_editor_property("frames_per_second", float(fps))
    mat = eal.load_asset(MATERIALS.get((a or {}).get("material", "masked"), MATERIALS["masked"]))
    if mat: fb.set_editor_property("default_material", mat)   # the flipbook component renders with the FLIPBOOK material, not the sprite one
    eal.save_loaded_asset(fb)
    return fb

def verify(a, tex, sprites, fb):
    r = {"texture": tex.get_path_name(), "texture_size": [tex.blueprint_get_size_x(), tex.blueprint_get_size_y()],
         "filter": str(tex.get_editor_property("filter")), "lod_group": str(tex.get_editor_property("lod_group")),
         "address": str(tex.get_editor_property("address_x")), "sprites": []}
    for s in sprites:
        dim = s.get_editor_property("source_dimension"); ppuu = s.get_editor_property("pixels_per_unreal_unit")
        r["sprites"].append({"path": s.get_path_name(), "uv": [s.get_editor_property("source_uv").x, s.get_editor_property("source_uv").y],
                             "dim_px": [dim.x, dim.y], "ppuu": ppuu, "base_size_uu": [round(dim.x / ppuu, 3), round(dim.y / ppuu, 3)],
                             "pivot": str(s.get_editor_property("pivot_mode")),
                             "material": s.get_editor_property("default_material").get_name()})
    if fb:
        r["flipbook"] = fb.get_path_name(); r["flipbook_frames"] = fb.get_num_frames(); r["flipbook_fps"] = fb.get_editor_property("frames_per_second")
        r["flipbook_material"] = fb.get_editor_property("default_material").get_name()
        r["flipbook_keyframes"] = [k.get_editor_property("sprite").get_name() for k in fb.get_editor_property("key_frames")]
    return r

def main():
    report = {"root": ROOT, "processed": PROCESSED, "items": []}
    by_id = {a["id"]: a for a in CFG["assets"]}
    todo = [a for a in CFG["assets"]] if (not ids or ids == ["all"]) else [by_id[i] for i in ids if i in by_id]
    report["unknown_ids"] = [i for i in ids if i != "all" and i not in by_id]
    for a in todo:
        png = os.path.join(PROCESSED, a["texture"] + ".png")
        item = {"id": a["id"]}
        if not os.path.isfile(png):
            item["status"] = "skipped (no processed PNG)"; report["items"].append(item); continue
        try:
            tex = import_texture(a, png)
            W, H = tex.blueprint_get_size_x(), tex.blueprint_get_size_y()
            cw, ch = a["canvas"]
            sprites, fb = [], None
            if a["kind"] == "sheet":
                n = W // cw
                for k in range(n):
                    sprites.append(make_sprite("%s/Sprites/%s_%02d" % (ROOT, a["sprite"], k), tex, (k * cw, 0), (cw, ch), a))
                sel = a.get("flipbook_frames")   # optional subset, e.g. Jump uses only the airborne frame [1]
                fb_sprites = [sprites[i] for i in sel] if sel else sprites
                fb = make_flipbook("%s/Flipbooks/%s" % (ROOT, a["flipbook"]), fb_sprites, a.get("fps", 10), a)
            else:
                sprites.append(make_sprite("%s/Sprites/%s" % (ROOT, a["sprite"]), tex, (0, 0), (W, H), a))
            for ex in a.get("extra_sprites", []):   # sub-region sprites from the same texture (e.g. one spike period for tiling)
                sprites.append(make_sprite("%s/Sprites/%s" % (ROOT, ex["name"]), tex, tuple(ex["uv"]), tuple(ex["dim"]), a))
            item.update(verify(a, tex, sprites, fb)); item["status"] = "ok"
        except Exception:
            item["status"] = "error"; item["error"] = traceback.format_exc()
        report["items"].append(item)
    os.makedirs(os.path.dirname(REPORT), exist_ok=True)
    json.dump(report, open(REPORT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

main()
