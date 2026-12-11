# Stage 5C PIE audio monitor (editor-only test tool; the game never depends on it).
#   start <tag> : register a per-frame Slate callback that watches every AudioComponent playing a BGM_LA_* / SFX_LA_* asset
#   dump  <tag> : write FinalArt/_Reports/ui5c_audio_<tag>.json (monitor keeps running)
#   stop  <tag> : dump + unregister
# Logged: every new SFX/BGM component (sound, world, game time, game paused, bIsUISound, mission snapshot),
#         every change of the BGM state set (sound, play state, world), max simultaneous audible BGM components.
import unreal, json, os, sys, time, builtins
REP = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "_Reports")
mode = sys.argv[1] if len(sys.argv) > 1 else "dump"; tag = sys.argv[2] if len(sys.argv) > 2 else "run"
GS = unreal.GameplayStatics
MMC = unreal.load_object(None, "/Game/LightAwakens/Blueprints/BP_LA_MissionManager.BP_LA_MissionManager_C")
def gw(): return unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
def snap(W):
    try:
        m = GS.get_actor_of_class(W, MMC)
        if not m: return None
        return {k: m.get_editor_property(k) for k in ("RemainingTime", "DeathCount", "CurrentSeeds", "TotalCollectedSeeds", "LitLanternCount", "bMissionComplete", "bLevelComplete", "bLevelFailed")}
    except Exception as e: return str(e)[:80]
def dump(S, name):
    D = {k: v for k, v in S.items() if k not in ("h", "seen", "prev", "last_bgm")}
    ev = S["events"]; sfx = [e["snd"] for e in ev if e["snd"].startswith("SFX")]
    D["summary"] = {"frames": S["frames"], "max_audible_bgm": S["max_bgm"], "bgm_started": [(e["snd"], e["world"]) for e in ev if e["snd"].startswith("BGM")],
                    "sfx_counts": {s: sfx.count(s) for s in sorted(set(sfx))}, "err": S.get("err")}
    json.dump(D, open(os.path.join(REP, "ui5c_audio_%s.json" % name), "w"), indent=1, default=str)
if mode == "start":
    if hasattr(builtins, "LA_AUD"):
        try: unreal.unregister_slate_post_tick_callback(builtins.LA_AUD["h"])
        except Exception: pass
    S = {"tag": tag, "t0": time.time(), "frames": 0, "events": [], "bgm_changes": [], "max_bgm": 0, "seen": set(), "prev": set(), "last_bgm": None}
    def tick(dt):
        try:
            S["frames"] += 1
            W = gw(); paused = GS.is_game_paused(W) if W else None
            bgm = []; cur = set()
            for c in unreal.ObjectIterator(unreal.AudioComponent):
                try:
                    snd = c.get_editor_property("sound")
                    if not snd: continue
                    n = snd.get_name()
                    if not (n.startswith("BGM_LA") or n.startswith("SFX_LA")): continue
                    w = c.get_world(); wn = w.get_name() if w else None
                    key = c.get_path_name() + "@" + str(wn); cur.add(key)
                    if key not in S["prev"]:   # new = not present last frame (names repeat when a level reloads)
                        S["seen"].add(key)
                        S["events"].append({"t": round(time.time() - S["t0"], 3), "snd": n, "world": wn, "comp": key.split(".")[-1],
                                            "gt": round(GS.get_time_seconds(W), 3) if W else None, "game_paused": paused,
                                            "ui": c.get_editor_property("is_ui_sound"), "playing": c.is_playing(), "mission": snap(W) if W else None})
                    if n.startswith("BGM"):
                        bgm.append((n, str(c.get_play_state()).split(".")[-1].split(":")[0], wn, key.split(".")[-1]))
                except Exception: pass
            S["prev"] = cur
            aud = [b for b in bgm if b[1] in ("PLAYING", "FADING_IN", "FADING_OUT")]
            S["max_bgm"] = max(S["max_bgm"], len(aud))
            sig = tuple(sorted(bgm))
            if sig != S["last_bgm"]:
                S["last_bgm"] = sig
                S["bgm_changes"].append({"t": round(time.time() - S["t0"], 3), "gt": round(GS.get_time_seconds(W), 3) if W else None,
                                         "world": W.get_name() if W else None, "game_paused": paused, "bgm": bgm})
        except Exception as e: S["err"] = str(e)[:200]
    S["h"] = unreal.register_slate_post_tick_callback(tick); builtins.LA_AUD = S
elif mode in ("dump", "stop"):
    S = builtins.LA_AUD
    if mode == "stop": unreal.unregister_slate_post_tick_callback(S["h"])
    dump(S, tag)
