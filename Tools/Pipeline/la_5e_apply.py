# Stage 5E: remove the player-initiated Esc pause (minimal edit, no assets deleted).
#   1) IMC_LA_Default: drop the Escape -> IA_LA_Pause mapping (IA_LA_Pause asset kept)
#   2) BP_LA_PlayerController EventGraph: delete the IA_LA_Pause event + its LA_TogglePause call;
#      BeginPlay no longer creates WBP_LA_Pause (CreateWidget + SetPauseWidget spliced out of the exec chain)
#   3) LA_TogglePause / LA_Pause: bodies emptied (functions kept, now no-ops)
#   4) LA_Resume / LA_ShowResult: the RemoveFromParent(PauseWidget) step spliced out (widget no longer exists);
#      every SetGamePaused / input-mode / result step stays untouched
#   5) WBP_LA_Instructions: row 5 Esc/暫停遊戲 -> 滑鼠左鍵/操作遊戲介面; row 4 text -> 重新挑戰目前關卡
# usage: py la_5e_apply.py [dry|apply]   -> FinalArt/_Reports/apply5e_<mode>.json
import json, sys, traceback, unreal
MODE = [a for a in sys.argv[1:] if not a.endswith(".py")]
MODE = MODE[0] if MODE else "dry"
APPLY = MODE == "apply"
OUT = "C:/Users/USER/Downloads/LightAwakens/FinalArt/_Reports/apply5e_%s.json" % MODE
R = {"mode": MODE, "imc": [], "graph": [], "text": [], "compiled": [], "saved": [], "err": []}
from editor_toolset.toolsets.blueprint import BlueprintTools as BT
def gp(o, k, d=None):
    try: return o.get_editor_property(k)
    except Exception: return getattr(o, k, d)
PC = "/Game/LightAwakens/Blueprints/BP_LA_PlayerController"
PCG = PC + ".BP_LA_PlayerController:"
INS = "/Game/LightAwakens/UI/WBP_LA_Instructions"
IMC = "/Game/LightAwakens/Input/IMC_LA_Default"
changed = set()

def info(n): return BT.get_node_infos([n])[0]
def tid(n): return str(gp(info(n), "type_id"))
def nname(n): return n.get_name()
def node(graph, name): return unreal.find_object(None, PCG + graph + "." + name)
def links(pin): return list(gp(pin, "connected_pins") or [])
def pnode(pid): return gp(pid, "node")

def delete(n, why):
    R["graph"].append({"op": "delete", "node": n.get_path_name().split(":")[-1], "type": tid(n), "why": why})
    if APPLY: BT.delete_node(n)

def splice(n, why):
    """remove an impure node from its exec chain: previous exec -> next exec, then drop now-unused pure feeders"""
    i = info(n)
    ein = [p for p in gp(i, "input_pins") if str(gp(p, "type_id")) == "Exec"]
    eout = [p for p in gp(i, "output_pins") if str(gp(p, "type_id")) == "Exec"]
    srcs = links(ein[0]) if ein else []
    dsts = links(eout[0]) if eout else []
    feeders = []
    for p in gp(i, "input_pins"):
        if str(gp(p, "type_id")) == "Exec": continue
        for c in links(p):
            f = pnode(c)
            fi = info(f)
            if not any(str(gp(q, "type_id")) == "Exec" for q in list(gp(fi, "input_pins")) + list(gp(fi, "output_pins"))):
                feeders.append(f)
    R["graph"].append({"op": "splice", "node": n.get_path_name().split(":")[-1], "type": str(gp(i, "type_id")), "why": why,
                       "prev": [pnode(s).get_name() for s in srcs], "next": [pnode(d).get_name() for d in dsts],
                       "feeders": [f.get_name() for f in feeders]})
    if APPLY:
        BT.delete_node(n)
        for s in srcs:
            for d in dsts:
                BT.connect_pins(s, d)
    for f in feeders:
        fi = info(f)
        used = [c for p in list(gp(fi, "output_pins")) + list(gp(fi, "input_pins")) for c in links(p)
                if not APPLY and pnode(c) != n or APPLY]
        if not used: delete(f, "pure feeder of removed node, now unused")
        else: R["graph"].append({"op": "keep_feeder", "node": f.get_name(), "still_used_by": [pnode(c).get_name() for c in used]})

def pause_widget_removals(graph):
    g = unreal.find_object(None, PCG + graph)
    out = []
    for n in BT.find_nodes(g, "Remove"):
        i = info(n)
        if "RemoveFromParent" not in str(gp(i, "type_id")): continue
        for p in gp(i, "input_pins"):
            for c in links(p):
                if str(gp(info(pnode(c)), "type_id")).endswith("GetPauseWidget"): out.append(n)
    return out

try:
    ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
    if ues.get_game_world(): raise RuntimeError("PIE running - abort")
    R["dirty_before"] = [str(p.get_name()) for p in unreal.EditorLoadingAndSavingUtils.get_dirty_content_packages()]

    # 1) IMC
    imc = unreal.load_asset(IMC)
    dkm = imc.get_editor_property("default_key_mappings")
    maps = list(dkm.get_editor_property("mappings"))
    keep = [m for m in maps if not (m.get_editor_property("action") and m.get_editor_property("action").get_name() == "IA_LA_Pause")]
    R["imc"] = {"before": [[m.get_editor_property("action").get_name(), str(m.get_editor_property("key").get_editor_property("key_name"))] for m in maps],
                "removed": len(maps) - len(keep)}
    if APPLY and len(keep) != len(maps):
        imc.modify(); dkm.set_editor_property("mappings", keep); imc.set_editor_property("default_key_mappings", dkm); changed.add(IMC)
    R["imc"]["after"] = [[m.get_editor_property("action").get_name(), str(m.get_editor_property("key").get_editor_property("key_name"))]
                         for m in imc.get_editor_property("default_key_mappings").get_editor_property("mappings")]

    # 2) EventGraph
    unreal.load_asset(PC)
    ev = node("EventGraph", "K2Node_EnhancedInputAction_0"); call = node("EventGraph", "K2Node_CallFunction_61")
    assert ev and "IA_LA_Pause" in tid(ev), "pause event node not found"
    assert call and tid(call) == "|LA_TogglePause", "toggle call node not found"
    delete(call, "Esc event -> LA_TogglePause call")
    delete(ev, "Enhanced Input event IA_LA_Pause (Esc)")
    vs = node("EventGraph", "K2Node_VariableSet_25"); cw = node("EventGraph", "K2Node_CreateWidget_17")
    assert vs and tid(vs) == "|SetPauseWidget", "SetPauseWidget not found"
    assert cw and "WBP_LA_Pause" in str([gp(p, "value") for p in gp(info(cw), "input_pins")]), "CreateWidget(WBP_LA_Pause) not found"
    splice(vs, "BeginPlay: SetPauseWidget")
    splice(cw, "BeginPlay: CreateWidget WBP_LA_Pause")

    # 3) LA_TogglePause / LA_Pause -> no-op
    for fn in ("LA_TogglePause", "LA_Pause"):
        g = unreal.find_object(None, PCG + fn)
        for n in BT.find_nodes(g, ""):
            if n.get_class().get_name() in ("K2Node_FunctionEntry", "K2Node_FunctionResult"): continue
            delete(n, fn + " body")

    # 4) RemoveFromParent(PauseWidget) in LA_Resume / LA_ShowResult
    for fn in ("LA_Resume", "LA_ShowResult"):
        rs = pause_widget_removals(fn)
        assert len(rs) == 1, "%s: expected 1 RemoveFromParent(PauseWidget), got %d" % (fn, len(rs))
        splice(rs[0], fn + ": RemoveFromParent(PauseWidget)")
    if APPLY: changed.add(PC)

    # 5) Instructions text
    unreal.load_asset(INS)
    pre = INS + ".WBP_LA_Instructions:WidgetTree."
    for name, old, new in [("KeyTxt5", "Esc", "滑鼠左鍵"), ("KeyDesc5", "暫停遊戲", "操作遊戲介面"), ("KeyDesc4", "重新開始本關", "重新挑戰目前關卡")]:
        t = unreal.find_object(None, pre + name); s = str(t.get_editor_property("text"))
        R["text"].append({"widget": name, "old": s, "new": new, "expected_old": s == old})
        assert s == old, "unexpected text in " + name
        if APPLY: t.modify(); t.set_editor_property("text", unreal.Text(new)); changed.add(INS)

    if APPLY:
        for p in sorted(changed):
            a = unreal.load_asset(p)
            if isinstance(a, unreal.Blueprint):
                unreal.BlueprintEditorLibrary.compile_blueprint(a)
                R["compiled"].append([p, str(gp(a, "status"))])
            R["saved"].append([p, unreal.EditorAssetLibrary.save_asset(p, only_if_is_dirty=False)])
        R["dirty_after"] = [str(p.get_name()) for p in unreal.EditorLoadingAndSavingUtils.get_dirty_content_packages()]
except Exception:
    R["err"].append(traceback.format_exc()[-2000:])
json.dump(R, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
