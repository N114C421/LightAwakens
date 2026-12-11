# LightAwakens HD art "apply / replace" step (Unreal Editor Python).
#   py ".../la_art_apply.py" Lantern_Off Lantern_On            -> DRY RUN (default): report what would change, change nothing
#   py ".../la_art_apply.py" Lantern_Off Lantern_On --commit   -> back up Content/LightAwakens, then apply + compile + save
#   py ".../la_art_apply.py" Lantern_Off --revert --commit     -> point everything back to the placeholder ("old") assets
#   py ".../la_art_apply.py" --layers [--commit]               -> render layers (props behind the player, item 11)
# Placeholder assets are only ever READ, never modified. Only references (BP component defaults, CDO variables,
# level-instance variables, render order) are switched between placeholder and HD assets.
# Ops that need MCP (Blueprint pin literals, tiling Construction Script) are written to plan files in FinalArt/_Reports
# and executed by la_art_mcp_steps.md (Claude runs them through Unreal MCP).
import unreal, os, sys, json, shutil, time, traceback

HERE = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else "C:/Users/USER/Downloads/LightAwakens/FinalArt/_Pipeline"
FINALART = os.path.dirname(HERE)
PROJECT = os.path.dirname(FINALART)
CFG = json.load(open(os.path.join(HERE, "art_assets.json"), encoding="utf-8"))
args = [a for a in sys.argv[1:] if not a.endswith(".py")]
COMMIT, REVERT, LAYERS = "--commit" in args, "--revert" in args, "--layers" in args
ids = [a for a in args if not a.startswith("--")]
ROOT = CFG["unreal_root"]
BPDIR = "/Game/LightAwakens/Blueprints"
MAPDIR = "/Game/LightAwakens/Maps"
REP = os.path.join(FINALART, "_Reports")
eal = unreal.EditorAssetLibrary
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
log, pins, tiling, touched_bps, touched_levels = [], [], [], set(), set()

def hd_ref(a):
    if a["kind"] == "sheet":
        return "%s/Flipbooks/%s.%s" % (ROOT, a["flipbook"], a["flipbook"])
    return "%s/Sprites/%s.%s" % (ROOT, a["sprite"], a["sprite"])

def target_value(a, op):
    return op.get("old") if REVERT else hd_ref(a)

def short(o):
    return o.get_path_name() if o else "None"

def comp_template(bp, comp):
    return unreal.find_object(None, "%s/%s.%s_C:%s_GEN_VARIABLE" % (BPDIR, bp, bp, comp))

def cdo(bp):
    return unreal.get_default_object(eal.load_blueprint_class("%s/%s" % (BPDIR, bp)))

def set_prop(obj, prop, value_path, what):
    cur = obj.get_editor_property(prop)
    new = eal.load_asset(value_path) if value_path else None
    entry = {"what": what, "current": short(cur), "target": value_path, "changes": short(cur) != (short(new) if new else value_path)}
    if value_path and new is None:
        entry["error"] = "target asset not found (import it first)"
    elif COMMIT and entry["changes"]:
        obj.set_editor_property(prop, new); entry["applied"] = True
    log.append(entry)

def backup():
    dst = os.path.join(PROJECT, "Backups", "Stage4_apply_" + time.strftime("%Y%m%d_%H%M%S"))
    shutil.copytree(os.path.join(PROJECT, "Content", "LightAwakens"), os.path.join(dst, "Content", "LightAwakens"))
    open(os.path.join(dst, "README.txt"), "w").write("Automatic backup before la_art_apply.py --commit %s\nRestore: close editor, copy Content/LightAwakens back.\n" % " ".join(args))
    return dst

def bp_ops(a, op):
    k = op["op"]
    if k == "component_default":
        t = comp_template(op["bp"], op["component"])
        if t is None: log.append({"what": "%s.%s" % (op["bp"], op["component"]), "error": "component template not found"}); return
        set_prop(t, op["property"], target_value(a, op), "%s.%s.%s (component default)" % (op["bp"], op["component"], op["property"])); touched_bps.add(op["bp"])
    elif k == "cdo_subobject":
        sub = cdo(op["bp"]).get_editor_property(op["component"].lower())
        set_prop(sub, op["property"], target_value(a, op), "%s CDO.%s.%s" % (op["bp"], op["component"], op["property"])); touched_bps.add(op["bp"])
    elif k == "cdo_var":
        set_prop(cdo(op["bp"]), op["var"], target_value(a, op), "%s CDO.%s" % (op["bp"], op["var"])); touched_bps.add(op["bp"])
    elif k == "pin_retarget":
        old, new = (hd_ref(a), op["old"]) if REVERT else (op["old"], hd_ref(a))
        pins.append({"bp": op["bp"], "old": old, "new": new})
    elif k == "visual_fit":
        t = comp_template(op["bp"], op["component"])
        spr = eal.load_asset(hd_ref(a))
        if t is None or spr is None:
            log.append({"what": "visual_fit %s.%s" % (op["bp"], op["component"]),
                        "error": "component template not found" if t is None else "target asset not found (import it first)"}); return
        d = spr.get_editor_property("source_dimension"); p = spr.get_editor_property("pixels_per_unreal_unit")
        unit = op.get("unit", [64, 16])
        rel = unreal.Vector(1, 1, 1) if REVERT else unreal.Vector(unit[0] / (d.x / p), 1, unit[1] / (d.y / p))
        cur = t.get_editor_property("relative_scale3d")
        log.append({"what": "%s.%s relative_scale3d (visual only, collision untouched)" % (op["bp"], op["component"]), "current": str(cur), "target": str(rel)})
        set_prop(t, "source_sprite", op.get("old") if REVERT else hd_ref(a), "%s.%s.source_sprite" % (op["bp"], op["component"]))
        if COMMIT: t.set_editor_property("relative_scale3d", rel)
        touched_bps.add(op["bp"])
    elif k in ("tiling", "parallax"):
        tiling.append(dict(op, id=a["id"], sprite=hd_ref(a)))

def level_ops(level, items):
    if not items: return
    les.load_level("%s/%s" % (MAPDIR, level))
    acts = {x.get_actor_label(): x for x in eas.get_all_level_actors()}
    for a, op in items:
        act = acts.get(op["actor"])
        if act is None: log.append({"what": "%s/%s" % (level, op["actor"]), "error": "actor not found"}); continue
        if op["op"] == "instance_var":
            set_prop(act, op["var"], target_value(a, op), "%s/%s.%s (level instance)" % (level, op["actor"], op["var"]))
        elif op["op"] == "instance_visual":
            set_prop(act, op["var"], op.get("old") if REVERT else hd_ref(a), "%s/%s.%s (level instance)" % (level, op["actor"], op["var"]))
            spr = eal.load_asset(hd_ref(a))
            vis = [c for c in act.get_components_by_class(unreal.PaperSpriteComponent) if c.get_name() == op["component"]]
            if spr and vis:
                d = spr.get_editor_property("source_dimension"); p = spr.get_editor_property("pixels_per_unreal_unit"); s = act.get_actor_scale3d()
                disp = op["display"]
                rel = unreal.Vector(1, 1, 1) if REVERT else unreal.Vector(disp[0] / (d.x / p * s.x), 1, disp[1] / (d.y / p * s.z))
                log.append({"what": "%s/%s.%s relative_scale3d (visual only)" % (level, op["actor"], op["component"]), "current": str(vis[0].get_editor_property("relative_scale3d")), "target": str(rel)})
                if COMMIT: vis[0].set_editor_property("relative_scale3d", rel)
        touched_levels.add(level)
    if COMMIT: les.save_current_level()

def render_layers():
    for c in CFG["render_layers"]["components"]:
        if c["bp"] == "BP_LA_Player":
            t = cdo("BP_LA_Player").get_editor_property("sprite")
        else:
            t = comp_template(c["bp"], c["component"])
        if t is None: log.append({"what": "layer %s.%s" % (c["bp"], c["component"]), "error": "not found"}); continue
        loc = t.get_editor_property("relative_location"); pri = t.get_editor_property("translucency_sort_priority")
        y, p = (0.0, 0) if REVERT else (float(c["y"]), int(c["sort_priority"]))
        if c["component"] in ("GlowSprite", "CompleteGlow") and REVERT: y = -5.0
        log.append({"what": "layer %s.%s" % (c["bp"], c["component"]), "current": "y=%s prio=%s" % (loc.y, pri), "target": "y=%s prio=%s" % (y, p)})
        if COMMIT:
            t.set_editor_property("relative_location", unreal.Vector(loc.x, y, loc.z))
            t.set_editor_property("translucency_sort_priority", p)
        touched_bps.add(c["bp"])

def main():
    R = {"mode": ("COMMIT" if COMMIT else "DRY-RUN") + (" REVERT" if REVERT else ""), "ids": ids}
    try:
        dirty = [p.get_name() for p in unreal.EditorLoadingAndSavingUtils.get_dirty_map_packages()]
        if dirty: raise RuntimeError("unsaved maps are open, refusing to run: %s" % dirty)
        if COMMIT: R["backup"] = backup()
        by_id = {a["id"]: a for a in CFG["assets"]}
        sel = [by_id[i] for i in ids if i in by_id]
        R["unknown_ids"] = [i for i in ids if i not in by_id]
        per_level = {}
        for a in sel:
            for op in a.get("apply", []):
                if op["op"] in ("instance_var", "instance_visual"):
                    per_level.setdefault(op["level"], []).append((a, op))
                else:
                    bp_ops(a, op)
        if LAYERS: render_layers()
        for bp in sorted(touched_bps):
            if COMMIT:
                b = eal.load_asset("%s/%s" % (BPDIR, bp))
                unreal.BlueprintEditorLibrary.compile_blueprint(b); eal.save_loaded_asset(b)
        for lv, items in per_level.items():
            level_ops(lv, items)
        if per_level: les.load_level(MAPDIR + "/L_Forest")
        R["changes"] = log; R["touched_blueprints"] = sorted(touched_bps); R["touched_levels"] = sorted(touched_levels)
        json.dump({"commit": COMMIT, "items": pins}, open(os.path.join(REP, "pin_retarget_plan.json"), "w", encoding="utf-8"), indent=1)
        json.dump({"commit": COMMIT, "items": tiling}, open(os.path.join(REP, "tiling_plan.json"), "w", encoding="utf-8"), indent=1)
        R["pin_retarget_pending"] = len(pins); R["tiling_or_parallax_pending"] = len(tiling)
    except Exception:
        R["error"] = traceback.format_exc()
    json.dump(R, open(os.path.join(REP, "apply_report.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)

main()
