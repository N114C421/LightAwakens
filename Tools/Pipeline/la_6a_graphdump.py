# Stage 6A: export representative Blueprint graphs (node type, position, pins, links) as JSON for the node diagrams.
# Read-only: uses BlueprintTools.find_nodes / get_node_infos. Output: Deliverables/Blueprints/_data/<BP>__<Graph>.json
import json, os, traceback, unreal
OUTD = "C:/Users/USER/Downloads/LightAwakens/Deliverables/Blueprints/_data"; os.makedirs(OUTD, exist_ok=True)
LOG = {"ok": [], "err": []}
try:
    from editor_toolset.toolsets.blueprint import BlueprintTools as BT
    LOG["bt"] = str(BT)
except Exception:
    LOG["import_err"] = traceback.format_exc()
B = "/Game/LightAwakens/Blueprints/"
C = {"BP_LA_FireSeed": ["EventGraph"], "BP_LA_Lantern": ["TryLight"],
     "BP_LA_MissionManager": ["AddSeed", "TryConsumeSeed", "AddLitLantern", "SetCheckpoint", "CheckMission"],
     "BP_LA_Player": ["EventGraph"], "BP_LA_PlayerController": ["EventGraph"],
     "BP_LA_AudioManager": ["EventGraph", "LA_StartMusic", "LA_UpdatePause", "LA_CheckMission"], "BP_LA_Goal": ["OpenGoal"]}
def short(p): return str(p).split(":")[-1].split(".")[-1]
def gp(o, k, d=None):
    try: return o.get_editor_property(k)
    except Exception: return getattr(o, k, d)
def nref(n): return short(n.get_path_name()) if hasattr(n, "get_path_name") else short(n)
def pid(p): return {"node": nref(gp(p, "node")), "dir": str(gp(p, "direction")).split(".")[-1].split(":")[0], "idx": gp(p, "index_id", 0)}
def pin(p):
    return {"name": str(gp(p, "name")), "type": str(gp(p, "type_id")), "value": str(gp(p, "value") or ""), "id": pid(gp(p, "pin_id")),
            "links": [pid(c) for c in (gp(p, "connected_pins") or [])]}
def val(i):
    pos = gp(i, "position")
    return {"node": nref(gp(i, "node")), "type_id": str(gp(i, "type_id")), "x": gp(pos, "x", 0), "y": gp(pos, "y", 0),
            "in": [pin(p) for p in (gp(i, "input_pins") or [])], "out": [pin(p) for p in (gp(i, "output_pins") or [])]}
if "bt" in LOG:
    for bp, gs in C.items():
        for gname in gs:
            try:
                graph = unreal.find_object(None, B + bp + "." + bp + ":" + gname) or unreal.load_object(None, B + bp + "." + bp + ":" + gname)
                nodes = BT.find_nodes(graph, "")
                infos = BT.get_node_infos(nodes)
                json.dump([val(i) for i in infos] if not isinstance(infos, str) else infos,
                          open(os.path.join(OUTD, bp + "__" + gname + ".json"), "w", encoding="utf-8"), ensure_ascii=False, default=str)
                LOG["ok"].append([bp, gname, len(nodes)])
            except Exception:
                LOG["err"].append([bp, gname, traceback.format_exc()[-600:]])
json.dump(LOG, open(os.path.join(OUTD, "_log.json"), "w"), indent=1, default=str)
