# Stage 5E PIE helper (editor-side test tool only): lightweight Esc spam for use DURING a real-input playthrough.
# Injects IA_LA_Pause every <period> s for <dur> s and only reads cheap per-frame values (game paused, cursor),
# so it does not cause frame hitches that disturb the position-reactive bot (la_5e_escspam.py scans objects per press).
#   py la_5e_esclight.py <tag> <dur> <period>   -> FinalArt/_Reports/esclight5e_<tag>.json
import unreal, os, sys, json, time
a = [x for x in sys.argv[1:] if not x.endswith(".py")]
TAG = a[0] if a else "x"; DUR = float(a[1]) if len(a) > 1 else 30; PER = float(a[2]) if len(a) > 2 else 0.25
OUT = "C:/Users/USER/Downloads/LightAwakens/FinalArt/_Reports/esclight5e_%s.json" % TAG
if os.path.exists(OUT): os.remove(OUT)
GS = unreal.GameplayStatics; UES = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
IA = unreal.load_asset("/Game/LightAwakens/Input/IA_LA_Pause")
S = {"t0": time.time(), "last": 0, "presses": 0, "frames": 0, "paused_frames": 0, "cursor_frames_before_result": 0, "worlds": []}
def tick(dt):
    try:
        now = time.time() - S["t0"]; W = UES.get_game_world()
        if W is None or now > DUR:
            unreal.unregister_slate_post_tick_callback(S["h"])
            json.dump({k: v for k, v in S.items() if k != "h"}, open(OUT, "w"), indent=1); return
        if W.get_name() not in S["worlds"]: S["worlds"].append(W.get_name())
        S["frames"] += 1
        if GS.is_game_paused(W): S["paused_frames"] += 1
        pc = GS.get_player_controller(W, 0)
        if pc and pc.get_editor_property("show_mouse_cursor"):
            try: shown = pc.get_editor_property("bResultShown")
            except Exception: shown = True
            if not shown: S["cursor_frames_before_result"] += 1
        if now - S["last"] >= PER:
            S["last"] = now
            for x in unreal.ObjectIterator(unreal.EnhancedInputLocalPlayerSubsystem):
                if x.get_world() == W:
                    x.inject_input_vector_for_action(IA, unreal.Vector(1, 0, 0), [], []); S["presses"] += 1; break
    except Exception:
        import traceback; S["err"] = traceback.format_exc()[-600:]
        unreal.unregister_slate_post_tick_callback(S["h"]); json.dump({k: v for k, v in S.items() if k != "h"}, open(OUT, "w"), indent=1)
S["h"] = unreal.register_slate_post_tick_callback(tick)
