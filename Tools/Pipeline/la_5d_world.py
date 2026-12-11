import json, unreal
ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
g = ues.get_game_world(); e = ues.get_editor_world()
R = {"game": g.get_path_name() if g else None, "editor": e.get_path_name() if e else None,
     "game_time": unreal.GameplayStatics.get_time_seconds(g) if g else None,
     "real_time": unreal.GameplayStatics.get_real_time_seconds(g) if g else None,
     "worlds": [w.get_path_name() for w in unreal.ObjectIterator(unreal.World)][:20]}
json.dump(R, open("C:/Users/USER/Downloads/LightAwakens/FinalArt/_Reports/world5d.json", "w"), indent=1)
