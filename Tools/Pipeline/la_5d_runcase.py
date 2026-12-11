# Stage 5D copy.
# Stage 6A helper: run la_5d_cases.py <mode> (used through la_5c_launch.py, which cannot pass script args).
import runpy, sys
P = "C:/Users/USER/Downloads/LightAwakens/FinalArt/_Pipeline/"
MODE = open(P + "_case_mode.txt").read().strip()
sys.argv = [P + "la_5d_cases.py", MODE]; runpy.run_path(P + "la_5d_cases.py", run_name="__main__")
