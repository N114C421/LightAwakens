# Stage 5D test helper: after DELAY real seconds teleport the pawn onto the first actor of CLASS (+DZ). Editor-side only.
#   py la_5d_delaytp.py <Class> <dz> <delay>
import unreal, sys, time
a = [x for x in sys.argv[1:] if not x.endswith(".py")]
CLS, DZ, DELAY = a[0], float(a[1]), float(a[2])
st = {"t0": time.time()}
def tick(dt):
    if time.time() - st["t0"] < DELAY: return
    unreal.unregister_slate_post_tick_callback(st["h"])
    W = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world(); GS = unreal.GameplayStatics
    t = sorted([x for x in GS.get_all_actors_of_class(W, unreal.Actor) if x.get_class().get_name() == CLS], key=lambda x: x.get_actor_location().x)
    p = GS.get_player_pawn(W, 0)
    if t and p:
        l = t[0].get_actor_location(); pl = p.get_actor_location()
        p.set_actor_location(unreal.Vector(l.x, pl.y, l.z + DZ), False, True)
st["h"] = unreal.register_slate_post_tick_callback(tick)
