# Stage 6A: level-1 regression bundle, started by la_5c_launch.py right after L_Forest loads:
# audio monitor + transition watcher + full level-1 mission test (both run concurrently, as in Stage 5C).
import runpy, sys
P = "C:/Users/USER/Downloads/LightAwakens/FinalArt/_Pipeline/"
sys.argv = [P + "la_5c_audio.py", "start", "R6"]; runpy.run_path(P + "la_5c_audio.py", run_name="__main__")
sys.argv = [P + "la_6a_transition.py"]; runpy.run_path(P + "la_6a_transition.py", run_name="__main__")
sys.argv = [P + "la_6a_stage2_test.py"]; runpy.run_path(P + "la_6a_stage2_test.py", run_name="__main__")
