# Stage 4A: HD player animation QA, run DURING PIE. Real injected Move/Jump input only (one teleport to a flat spot).
# Records flipbook / frame / facing / height / foot-gap every tick. Output: FinalArt/_Reports/anim_qa_out.txt
import unreal, os, time, json
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), "_Reports", "anim_qa_out.txt")
GS = unreal.GameplayStatics
W = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
pawn = GS.get_player_character(W, 0)
pc = GS.get_player_controller(W, 0)
cmc = pawn.get_movement_component()
cap = pawn.get_editor_property("capsule_component")
spr = pawn.get_editor_property("sprite")
sub = None
for s in unreal.ObjectIterator(unreal.EnhancedInputLocalPlayerSubsystem): sub = s
MOVE = unreal.load_asset("/Game/LightAwakens/Input/IA_LA_Move"); JUMP = unreal.load_asset("/Game/LightAwakens/Input/IA_LA_Jump")
FEET_PX = 503.5          # measured foot line in every grounded frame (cell 256x512, pivot centre)
PPUU = 8.0
START = unreal.Vector(-400, 0, 95)   # flat ground near PlayerStart
# phase name, duration (s), move dir, jump
PLAN = [("idle", 1.6, 0, False), ("run_right", 1.4, 1, False), ("run_left", 1.4, -1, False),
        ("stop", 1.0, 0, False), ("jump", 1.6, 0, True), ("run_jump", 1.6, 1, True), ("settle", 0.8, 0, False)]
S = {"i": -1, "t": 0.0, "rows": [], "h": None}
def fb_name():
    f = spr.get_flipbook(); return f.get_name() if f else "None"
def fin(err=None):
    unreal.unregister_slate_post_tick_callback(S["h"])
    R = []
    if err: R.append("ERROR " + err)
    rows = S["rows"]
    R.append("capsule radius=%.1f halfheight=%.1f | sprite rel loc=%s rel scale=%s | walk=%.0f jumpZ=%.0f grav=%.2f" % (
        cap.get_unscaled_capsule_radius(), cap.get_unscaled_capsule_half_height(), spr.get_editor_property("relative_location"),
        spr.get_editor_property("relative_scale3d"), cmc.get_editor_property("max_walk_speed"), cmc.get_editor_property("jump_z_velocity"),
        cmc.get_editor_property("gravity_scale")))
    for ph, _, _, _ in PLAN:
        pr = [r for r in rows if r["ph"] == ph]
        if not pr: continue
        fbs = {}
        for r in pr: fbs.setdefault(r["fb"], set()).add(r["fr"])
        z = [r["z"] for r in pr]; yaw = sorted(set(r["yaw"] for r in pr)); vx = [r["vx"] for r in pr]
        g = [r["gap"] for r in pr if r["ground"]]
        R.append("[%s] flipbooks=%s | yaw=%s | vx %.0f..%.0f | z %.1f..%.1f (rise %.1f) | grounded foot gap %s" % (
            ph, {k: sorted(v) for k, v in fbs.items()}, yaw, min(vx), max(vx), min(z), max(z), max(z) - pr[0]["z"],
            ("%.2f..%.2f" % (min(g), max(g))) if g else "n/a"))
    # flipbook switches (sequence)
    seq = []
    for r in rows:
        if not seq or seq[-1][0] != r["fb"]: seq.append([r["fb"], r["t"]])
    R.append("flipbook sequence: " + " -> ".join("%s@%.2f" % (a, b) for a, b in seq))
    old = sorted(set(r["fb"] for r in rows if "_HD_" not in r["fb"]))
    R.append("non-HD flipbooks seen: %s" % (old or "none"))
    R.append("ticks=%d" % len(rows))
    open(OUT, "w", encoding="utf-8").write("\n".join(R))
def tick(dt):
    try:
        now = time.time()
        if S["i"] == -1:
            pawn.set_actor_location(START, False, True); cmc.stop_movement_immediately()
            S["i"] = 0; S["t"] = now + 0.6; S["t0"] = now + 0.6; S["jumped"] = False; return
        if now < S["t0"]: return
        ph, dur, d, jmp = PLAN[S["i"]]
        el = now - S["t"]
        if el > dur:
            S["i"] += 1; S["t"] = now; S["jumped"] = False
            if S["i"] >= len(PLAN): fin(); return
            ph, dur, d, jmp = PLAN[S["i"]]; el = 0
        if d: sub.inject_input_vector_for_action(MOVE, unreal.Vector(d, 0, 0), [], [])
        if jmp and not S["jumped"] and el > 0.15:
            sub.inject_input_vector_for_action(JUMP, unreal.Vector(1, 0, 0), [], []); S["jumped"] = True
        l = pawn.get_actor_location(); sl = spr.get_world_location(); sc = spr.get_world_scale()
        feet = sl.z - (FEET_PX - 256) / PPUU * sc.z
        S["rows"].append({"ph": ph, "t": now - S["t0"], "fb": fb_name(), "fr": spr.get_playback_position_in_frames(),
                          "yaw": round(pc.get_control_rotation().yaw), "z": l.z, "vx": pawn.get_velocity().x,
                          "ground": not cmc.is_falling(), "gap": feet - (l.z - cap.get_scaled_capsule_half_height())})
    except Exception:
        import traceback; fin(traceback.format_exc())
if os.path.exists(OUT): os.remove(OUT)
S["h"] = unreal.register_slate_post_tick_callback(tick)
