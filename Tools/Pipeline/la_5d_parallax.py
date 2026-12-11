# Stage 5D copy (outputs parallax_test5d_*.json).
# Stage 6A helper: parallax regression via la_4d_parallax_test.py (forest defaults / village tp=1900 pit=3062).
import runpy, sys, unreal
P = "C:/Users/USER/Downloads/LightAwakens/FinalArt/_Pipeline/"
W = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world().get_path_name()
args = ["tp=1900", "pit=3062", "out=parallax_test5d_village.json"] if "L_Village" in W else ["out=parallax_test5d_forest.json"]
sys.argv = [P + "la_4d_parallax_test.py"] + args; runpy.run_path(P + "la_4d_parallax_test.py", run_name="__main__")
