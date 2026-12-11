# Stage 5D PIE text/layout check (editor-side test tool only, never a game runtime dependency).
#   py la_5d_ui.py texts <tag>       -> every visible TextBlock in in-viewport widgets: text, absolute rect, desired vs allotted size
#                                       (clip check), pairwise overlap between visible text rects, old-name check
#   py la_5d_ui.py tp <ClassName> [dz] -> teleport the pawn onto the first actor of that class (+dz), e.g. BP_LA_Checkpoint_C
# Output: FinalArt/_Reports/ui5d_<mode>_<tag>.json
import unreal, os, sys, json, time
args = [a for a in sys.argv[1:] if not a.endswith(".py")]
mode = args[0] if args else "texts"
tag = args[1] if len(args) > 1 else "x"
REP = "C:/Users/USER/Downloads/LightAwakens/FinalArt/_Reports"
GS = unreal.GameplayStatics; SBL = getattr(unreal, "SlateBlueprintLibrary", None) or getattr(unreal, "SlateLibrary")
W = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
OLD = ["燈火守護者", "失光村莊", "Checkpoint", "checkpoint", "CheckPoint", "CHECKPOINT", "讓最後的火種"]

def visible(w):
    while w:
        v = w.get_visibility()
        if v in (unreal.SlateVisibility.COLLAPSED, unreal.SlateVisibility.HIDDEN): return False
        if w.get_render_opacity() <= 0.01: return False
        w = w.get_parent()
    return True

def texts():
    R = {"t": time.time(), "world": W.get_path_name() if W else None, "items": [], "clipped": [], "overlaps": [], "old_hits": []}
    vp = unreal.WidgetLayoutLibrary.get_viewport_size(W); R["viewport"] = [vp.x, vp.y]
    R["dpi_scale"] = unreal.WidgetLayoutLibrary.get_viewport_scale(W)
    roots = [u for u in unreal.ObjectIterator(unreal.UserWidget) if u.get_world() == W and u.is_in_viewport()]
    R["widgets_in_viewport"] = [u.get_class().get_name() for u in roots]
    for t in unreal.ObjectIterator(unreal.TextBlock):
        if t.get_world() != W: continue
        owner = t.get_outer()
        while owner and not isinstance(owner, unreal.UserWidget): owner = owner.get_outer()
        if not owner or not owner.is_in_viewport() or not visible(t): continue
        s = str(t.get_text())
        if not s.strip(): continue
        g = None; size = unreal.Vector2D(0, 0)
        for fn in ("get_cached_geometry", "get_paint_space_geometry", "get_tick_space_geometry"):
            try:
                gg = getattr(t, fn)(); ss = SBL.get_local_size(gg)
                if ss.x > 0: g, size = gg, ss; break
            except Exception: pass
        if g is None: g = t.get_cached_geometry()
        pos = SBL.local_to_absolute(g, unreal.Vector2D(0, 0)); abs_size = SBL.get_absolute_size(g)
        t.force_layout_prepass(); d = t.get_desired_size()
        it = {"wbp": owner.get_class().get_name(), "name": t.get_name(), "text": s,
              "rect": [round(pos.x, 1), round(pos.y, 1), round(pos.x + abs_size.x, 1), round(pos.y + abs_size.y, 1)],
              "local": [round(size.x, 1), round(size.y, 1)], "desired": [round(d.x, 1), round(d.y, 1)],
              "wrap": bool(t.get_editor_property("auto_wrap_text"))}
        R["items"].append(it)
        if size.x > 0 and (d.x > size.x + 1.5 and not it["wrap"] or d.y > size.y + 1.5):
            R["clipped"].append(it)
        if any(o in s for o in OLD): R["old_hits"].append(it)
    its = R["items"]
    for i in range(len(its)):
        for j in range(i + 1, len(its)):
            a, b = its[i]["rect"], its[j]["rect"]
            ix = min(a[2], b[2]) - max(a[0], b[0]); iy = min(a[3], b[3]) - max(a[1], b[1])
            if ix > 2 and iy > 2: R["overlaps"].append([its[i]["wbp"] + "." + its[i]["name"], its[j]["wbp"] + "." + its[j]["name"], round(ix, 1), round(iy, 1)])
    mm = [a for a in GS.get_all_actors_of_class(W, unreal.Actor) if a.get_class().get_name() == "BP_LA_MissionManager_C"]
    if mm:
        m = mm[0]
        R["mgr"] = {k: str(m.get_editor_property(k)) for k in ("LevelDisplayName", "MessageText", "PromptText", "DeathCount", "bHasCheckpoint", "LitLanternCount", "RemainingTime", "bLevelComplete", "bLevelFailed")}
    pawn = GS.get_player_pawn(W, 0)
    if pawn: l = pawn.get_actor_location(); R["pawn"] = [round(l.x, 1), round(l.z, 1)]
    R["paused"] = GS.is_game_paused(W)
    return R

def tp():
    cls = args[1]; dz = float(args[2]) if len(args) > 2 else 0.0
    a = [x for x in GS.get_all_actors_of_class(W, unreal.Actor) if x.get_class().get_name() == cls]
    pawn = GS.get_player_pawn(W, 0)
    if not a or not pawn: return {"ok": False, "found": len(a)}
    a.sort(key=lambda x: x.get_actor_location().x)
    l = a[0].get_actor_location(); pl = pawn.get_actor_location()
    pawn.set_actor_location(unreal.Vector(l.x, pl.y, l.z + dz), False, True)
    return {"ok": True, "target": [l.x, l.z], "pawn": [pawn.get_actor_location().x, pawn.get_actor_location().z]}

R = texts() if mode == "texts" else tp()
json.dump(R, open(os.path.join(REP, "ui5d_%s_%s.json" % (mode, tag if mode == "texts" else "tp")), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
