# Stage 5D copy.
# Stage 6A helper: run la_5d_cycle.py 4 (via la_5c_launch.py, which cannot pass script args).
import runpy, sys
P = "C:/Users/USER/Downloads/LightAwakens/FinalArt/_Pipeline/"
sys.argv = [P + "la_5d_cycle.py", "4"]; runpy.run_path(P + "la_5d_cycle.py", run_name="__main__")
