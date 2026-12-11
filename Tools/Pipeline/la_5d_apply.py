# Stage 5D: player-visible text revision (喚光 / 永夜之村 / 重生點 / 用光明點亮黑暗).
# Only text values + the main-menu Chinese title / tagline font size, letter spacing and padding are changed.
# usage: py la_5d_apply.py [dry|apply]   -> FinalArt/_Reports/apply5d_<mode>.json
import json, sys, traceback, unreal
MODE = sys.argv[1] if len(sys.argv) > 1 else "dry"
OUT = "C:/Users/USER/Downloads/LightAwakens/FinalArt/_Reports/apply5d_%s.json" % MODE
R = {"mode": MODE, "widgets": [], "pins": [], "layout": [], "level": [], "compiled": [], "saved": [], "err": []}
from editor_toolset.toolsets.blueprint import BlueprintTools as BT

REPL = [("「讓最後的火種，喚醒沉睡的世界。」", "用光明點亮黑暗"),
        ("讓最後的火種，喚醒沉睡的世界。", "用光明點亮黑暗"),
        ("燈火守護者", "喚光"),
        ("失光村莊", "永夜之村"),
        ("回到最近的 Checkpoint", "回到最近啟用的重生點"),
        ("已啟用 Checkpoint", "已啟用重生點"),
        (" Checkpoint", "重生點"), ("Checkpoint", "重生點"), ("checkpoint", "重生點"),
        ("CheckPoint", "重生點"), ("CHECKPOINT", "重生點")]
def fix(s):
    n = s
    for a, b in REPL: n = n.replace(a, b)
    return n
def gp(o, k, d=None):
    try: return o.get_editor_property(k)
    except Exception: return getattr(o, k, d)

UI = "/Game/LightAwakens/UI/"
WBPS = ["WBP_LA_MainMenu", "WBP_LA_Instructions", "WBP_LA_HUD", "WBP_LA_Pause", "WBP_LA_Result"]
BPS = ["/Game/LightAwakens/Blueprints/BP_LA_MissionManager", "/Game/LightAwakens/Blueprints/BP_LA_Lantern",
       "/Game/LightAwakens/Blueprints/BP_LA_Checkpoint", "/Game/LightAwakens/Blueprints/BP_LA_Player",
       "/Game/LightAwakens/Blueprints/BP_LA_PlayerController", "/Game/LightAwakens/Blueprints/BP_LA_DeathZone",
       "/Game/LightAwakens/Blueprints/BP_LA_Goal", "/Game/LightAwakens/Blueprints/BP_LA_GameMode"]
changed = set()
try:
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
    R["pie"] = bool(ues.get_game_world())
    w = ues.get_editor_world(); R["map"] = w.get_path_name() if w else None
    R["dirty_maps"] = [str(p.get_name()) for p in unreal.EditorLoadingAndSavingUtils.get_dirty_map_packages()]
    R["dirty_content"] = [str(p.get_name()) for p in unreal.EditorLoadingAndSavingUtils.get_dirty_content_packages()]
    if R["pie"]: raise RuntimeError("PIE running - abort")

    # 1) widget static text (TextBlock / any widget with a 'text' property in the widget trees)
    for wb in WBPS:
        p = UI + wb; unreal.load_asset(p)
        for t in unreal.ObjectIterator(unreal.TextBlock):
            path = t.get_path_name()
            if not path.startswith(p + "." + wb + ":WidgetTree."): continue
            s = str(t.get_editor_property("text")); n = fix(s)
            if n != s:
                R["widgets"].append({"wbp": wb, "widget": t.get_name(), "old": s, "new": n})
                if MODE == "apply":
                    t.modify(); t.set_editor_property("text", unreal.Text(n)); changed.add(p)

    # 2) main-menu logo layout (Chinese title now 2 characters)
    mm = UI + "WBP_LA_MainMenu.WBP_LA_MainMenu:WidgetTree."
    for name, size, spacing, pad in [("LogoZH", 80, 600, None), ("Tagline", 28, 280, None)]:
        t = unreal.find_object(None, mm + name)
        f = t.get_editor_property("font")
        old = {"size": f.size, "letter_spacing": f.letter_spacing}
        sl = t.get_editor_property("slot"); op = sl.get_editor_property("padding")
        # Slate adds letter spacing after every glyph incl. the last -> shift right by that amount to stay optically centred
        trail = round(size * spacing / 1000.0)
        newpad = unreal.Margin(trail, op.top, 0, op.bottom)
        R["layout"].append({"widget": name, "old": old, "new": {"size": size, "letter_spacing": spacing},
                            "old_pad": [op.left, op.top, op.right, op.bottom], "new_pad": [trail, op.top, 0, op.bottom]})
        if MODE == "apply":
            t.modify(); f.size = size; f.letter_spacing = spacing; t.set_editor_property("font", f)
            sl.modify(); sl.set_editor_property("padding", newpad); changed.add(UI + "WBP_LA_MainMenu")

    # 3) Blueprint pin literals (dynamic messages)
    for p in BPS + [UI + w for w in WBPS]:
        unreal.load_asset(p)
        for g in [g for g in unreal.ObjectIterator(unreal.EdGraph) if g.get_path_name().startswith(p + ".")]:
            infos = BT.get_node_infos(BT.find_nodes(g, ""))
            for i in infos:
                for pin in (gp(i, "input_pins") or []):
                    v = str(gp(pin, "value") or "")
                    if not v or "/Game/" in v or "/Script/" in v: continue
                    n = fix(v)
                    if n != v:
                        R["pins"].append({"bp": p.split("/")[-1], "graph": g.get_name(), "node": gp(i, "node").get_name(),
                                          "pin": str(gp(pin, "name")), "old": v, "new": n})
                        if MODE == "apply":
                            res = BT.set_pin_value(gp(pin, "pin_id"), n); R["pins"][-1]["result"] = str(res); changed.add(p)

    # 4) compile + save changed assets
    if MODE == "apply":
        for p in sorted(changed):
            bp = unreal.load_asset(p)
            unreal.BlueprintEditorLibrary.compile_blueprint(bp)
            R["compiled"].append([p, str(gp(bp, "status"))])
            R["saved"].append([p, unreal.EditorAssetLibrary.save_asset(p, only_if_is_dirty=False)])
except Exception:
    R["err"].append(traceback.format_exc()[-1500:])
json.dump(R, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
