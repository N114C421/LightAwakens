# Stage 5D read-only probe: text-bearing pins in LightAwakens BPs, editor map, PIE state.
import json, unreal, traceback
OUT = "C:/Users/USER/Downloads/LightAwakens/FinalArt/_Reports/probe5d_out.json"
R = {"pins": [], "err": []}
from editor_toolset.toolsets.blueprint import BlueprintTools as BT
def gp(o, k, d=None):
    try: return o.get_editor_property(k)
    except Exception: return getattr(o, k, d)
try:
    R["pie"] = bool(unreal.EditorLevelLibrary.get_game_world()) if hasattr(unreal.EditorLevelLibrary, "get_game_world") else "?"
    R["map"] = unreal.EditorLevelLibrary.get_editor_world().get_path_name()
except Exception: R["err"].append(traceback.format_exc()[-300:])
bps = ["BP_LA_MissionManager", "BP_LA_Checkpoint", "BP_LA_Player", "BP_LA_PlayerController", "BP_LA_Lantern", "BP_LA_DeathZone", "BP_LA_Goal", "BP_LA_FireSeed", "BP_LA_GameMode", "BP_LA_MenuPlayerController", "BP_LA_AudioManager"]
uis = ["WBP_LA_HUD", "WBP_LA_Result", "WBP_LA_Pause", "WBP_LA_MainMenu", "WBP_LA_Instructions"]
paths = ["/Game/LightAwakens/Blueprints/" + b for b in bps] + ["/Game/LightAwakens/UI/" + u for u in uis]
for p in paths:
    bp = unreal.load_asset(p)
    if not bp: R["err"].append("noload " + p); continue
    graphs = [g for g in unreal.ObjectIterator(unreal.EdGraph) if g.get_path_name().startswith(p + ".")]
    for g in graphs:
        try:
            infos = BT.get_node_infos(BT.find_nodes(g, ""))
            for i in infos:
                for pin in (gp(i, "input_pins") or []):
                    v = str(gp(pin, "value") or "")
                    if v and (any('\u4e00' <= c <= '\u9fff' for c in v) or "heckpoint" in v and "/Game/" not in v):
                        R["pins"].append({"bp": p.split("/")[-1], "graph": g.get_name(), "node": str(gp(i, "node").get_name()), "pin": str(gp(pin, "name")), "value": v})
        except Exception: R["err"].append([p, g.get_name(), traceback.format_exc()[-300:]])
json.dump(R, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
