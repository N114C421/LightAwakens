# Stage 5E: read-only probe — Instructions widget tree, IMC mappings, pause references in graphs.
# usage: py la_5e_probe.py  -> FinalArt/_Reports/probe5e.json
import json, traceback, unreal
OUT = "C:/Users/USER/Downloads/LightAwakens/FinalArt/_Reports/probe5e.json"
R = {"instr": [], "imc": [], "refs": [], "err": []}
from editor_toolset.toolsets.blueprint import BlueprintTools as BT
def gp(o, k, d=None):
    try: return o.get_editor_property(k)
    except Exception: return getattr(o, k, d)
try:
    p = "/Game/LightAwakens/UI/WBP_LA_Instructions"; unreal.load_asset(p)
    pre = p + ".WBP_LA_Instructions:WidgetTree."
    for w in unreal.ObjectIterator(unreal.Widget):
        path = w.get_path_name()
        if not path.startswith(pre): continue
        e = {"name": w.get_name(), "cls": w.get_class().get_name()}
        par = w.get_parent()
        e["parent"] = par.get_name() if par else None
        if par:
            try: e["index"] = par.get_child_index(w)
            except Exception: pass
        sl = gp(w, "slot")
        if sl:
            e["slot"] = sl.get_class().get_name()
            for k in ("padding", "row", "column", "size", "horizontal_alignment", "vertical_alignment"):
                v = gp(sl, k)
                if v is not None: e["slot_" + k] = str(v)
        if isinstance(w, unreal.TextBlock):
            e["text"] = str(gp(w, "text")); f = gp(w, "font"); e["font_size"] = f.size if f else None
        e["vis"] = str(gp(w, "visibility"))
        R["instr"].append(e)
    imc = unreal.load_asset("/Game/LightAwakens/Input/IMC_LA_Default")
    for m in imc.get_editor_property("default_key_mappings").get_editor_property("mappings"):
        a = m.get_editor_property("action")
        R["imc"].append([a.get_name() if a else None, str(m.get_editor_property("key").get_editor_property("key_name"))])
    for bp in ["/Game/LightAwakens/Blueprints/BP_LA_AudioManager", "/Game/LightAwakens/Blueprints/BP_LA_MenuPlayerController",
               "/Game/LightAwakens/Blueprints/BP_LA_MissionManager", "/Game/LightAwakens/Blueprints/BP_LA_Player",
               "/Game/LightAwakens/UI/WBP_LA_Instructions", "/Game/LightAwakens/UI/WBP_LA_Pause", "/Game/LightAwakens/UI/WBP_LA_HUD",
               "/Game/LightAwakens/UI/WBP_LA_Result", "/Game/LightAwakens/UI/WBP_LA_MainMenu"]:
        unreal.load_asset(bp)
        for g in [g for g in unreal.ObjectIterator(unreal.EdGraph) if g.get_path_name().startswith(bp + ".")]:
            for i in BT.get_node_infos(BT.find_nodes(g, "")):
                t = str(gp(i, "type_id")) + " " + " ".join(str(gp(p, "value") or "") for p in (gp(i, "input_pins") or []))
                if any(k in t.lower() for k in ("pause", "resume", "paused", "esc")):
                    R["refs"].append([bp.split("/")[-1], g.get_name(), gp(i, "node").get_name(), t[:200]])
except Exception:
    R["err"].append(traceback.format_exc()[-1500:])
json.dump(R, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
