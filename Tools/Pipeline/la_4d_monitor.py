# Stage 4D PIE monitor (visual verification only). Runs on every Slate tick while PIE is running and the world contains a
# BP_LA_ParallaxBackground. Per frame it records:
#   * camera = the pawn's actual CameraComponent (SideCamera) world X/Z (+ difference to the PlayerCameraManager location)
#   * formula error: |layer - (init_layer + (cam - init_cam) * (1 - p))|  (X and Z), max over the run
#   * coverage margins for visible half-heights 461.1 (current PIE 1145x528), 562.5 (16:9), 750 (4:3) and half-width 1000:
#       Far : all four sides must be covered by its sprite bounds
#       Mid/Near : left/right + bottom (their top rows are transparent and show the Far layer behind)
#     minimum margin over the run (negative = an edge would be visible) + the camera position where it happened
#   * camera X/Z extremes
# usage: py la_4d_monitor.py start [seconds=900] | stop     -> FinalArt/_Reports/monitor4d_out.json (rewritten every ~1 s and at stop)
import unreal, os, sys, time, json, builtins
args = [a for a in sys.argv[1:] if not a.endswith(".py")]
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "_Reports", "monitor4d_out.json")
HALF_H = {"current_1145x528": 2000.0 * 528 / 1145 / 2, "16:9": 562.5, "4:3": 750.0}
UES = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
def stop():
    h = getattr(builtins, "_la4d_mon", None)
    if h is not None:
        unreal.unregister_slate_post_tick_callback(h); builtins._la4d_mon = None
    st = getattr(builtins, "_la4d_state", None)
    if st: st["R"]["stopped"] = True; json.dump(st["R"], open(OUT, "w"), indent=1, default=str)
if args and args[0] == "stop":
    stop()
else:
    stop()
    LIMIT = float(args[1]) if len(args) > 1 else 900.0
    R = {"started": time.strftime("%H:%M:%S"), "frames": 0, "worlds": {}, "notes": []}
    S = {"R": R, "t0": time.time(), "last": 0.0, "world": None, "par": None}
    builtins._la4d_state = S
    def setup(W):
        acts = unreal.GameplayStatics.get_all_actors_of_class(W, unreal.Actor)
        par = [a for a in acts if a.get_class().get_name() == "BP_LA_ParallaxBackground_C"]
        S["par"] = par[0] if par else None
        S["world"] = W.get_path_name()
        if S["world"] not in R["worlds"]:
            R["worlds"][S["world"]] = {"has_parallax": bool(par), "frames": 0}
        S["W"] = W
    def tick(dt):
        try:
            if time.time() - S["t0"] > LIMIT: stop(); return
            W = UES.get_game_world()
            if W is None: return
            if S["world"] != W.get_path_name(): setup(W)
            WR = R["worlds"][S["world"]]
            pawn = unreal.GameplayStatics.get_player_pawn(W, 0)
            if pawn is None or S["par"] is None: return
            # camera actually rendered last frame = PlayerCameraManager POV (computed from the pawn's SideCamera at the end of the
            # world tick). Using it (not the live component) avoids false errors when a test script teleports the pawn between ticks.
            cm = unreal.GameplayStatics.get_player_camera_manager(W, 0)
            if cm is None: return
            cam = cm.get_camera_location()
            p = S["par"]
            if not p.get_editor_property("bInitialized"): return
            WR["frames"] += 1; R["frames"] += 1
            ic = p.get_editor_property("InitCamera")
            WR["init_camera"] = [round(ic.x, 2), round(ic.y, 2), round(ic.z, 2)]
            cl = p.get_editor_property("CamLoc")   # camera value the BP used in its last PostUpdateWork tick
            WR["max_bp_camloc_vs_rendered_camera"] = max(WR.get("max_bp_camloc_vs_rendered_camera", 0.0), abs(cl.x - cam.x), abs(cl.z - cam.z))
            ex = WR.setdefault("cam_extremes", [cam.x, cam.x, cam.z, cam.z])
            ex[0] = min(ex[0], cam.x); ex[1] = max(ex[1], cam.x); ex[2] = min(ex[2], cam.z); ex[3] = max(ex[3], cam.z)
            for L in ("Far", "Mid", "Near"):
                comp = [c for c in p.get_components_by_class(unreal.PaperGroupedSpriteComponent) if c.get_name() == L + "Layer"][0]
                wl = comp.get_world_location(); init = p.get_editor_property(L + "Init"); k = 1.0 - p.get_editor_property(L + "Ratio")
                ex_x = init.x + (cam.x - ic.x) * k; ex_z = init.z + (cam.z - ic.z) * k
                err = max(abs(wl.x - ex_x), abs(wl.z - ex_z), abs(wl.y - init.y))
                LR = WR.setdefault(L, {"max_formula_error": 0.0})
                LR["max_formula_error"] = max(LR["max_formula_error"], err)
                bo, be, _ = unreal.SystemLibrary.get_component_bounds(comp)
                x0, x1, z0, z1 = bo.x - be.x, bo.x + be.x, bo.z - be.z, bo.z + be.z
                for name, hh in HALF_H.items():
                    m = [cam.x - 1000.0 - x0, x1 - (cam.x + 1000.0), (cam.z - hh) - z0]
                    if L == "Far": m.append(z1 - (cam.z + hh))
                    mm = min(m)
                    key = "min_margin_" + name
                    if key not in LR or mm < LR[key][0]:
                        LR[key] = [round(mm, 1), "cam=(%.0f,%.0f)" % (cam.x, cam.z), ["left", "right", "bottom", "top"][m.index(mm)]]
            if time.time() - S["last"] > 1.0:
                S["last"] = time.time()
                json.dump(R, open(OUT, "w"), indent=1, default=str)
        except Exception as e:
            R["notes"].append(str(e)[:300])
            if len(R["notes"]) > 20: stop()
    builtins._la4d_mon = unreal.register_slate_post_tick_callback(tick)
    json.dump(R, open(OUT, "w"), indent=1, default=str)
