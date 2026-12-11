# Stage 5C: import FinalArt/Audio WAVs -> /Game/LightAwakens/Audio/{BGM,SFX}; create Sound Classes; set looping / volume / class.
# Never replaces existing assets (stops if one exists). Writes _Reports/import5c_out.json
import unreal, os, json
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "Audio"); OUT = os.path.join(ROOT, "_Reports", "import5c_out.json")
EAL = unreal.EditorAssetLibrary; AT = unreal.AssetToolsHelpers.get_asset_tools()
R = {"imported": {}, "classes": {}, "errors": []}
BGM = {"BGM_LA_Menu": 0.30, "BGM_LA_Forest": 0.30, "BGM_LA_Village": 0.30}
SFX = {"SFX_LA_Collect": 0.60, "SFX_LA_Lantern": 0.60, "SFX_LA_Checkpoint": 0.60, "SFX_LA_Jump": 0.40,
       "SFX_LA_Death": 0.60, "SFX_LA_Gate": 0.60, "SFX_LA_Warning": 0.65, "SFX_LA_Victory": 0.70,
       "SFX_LA_Failure": 0.70, "SFX_LA_UI_Click": 0.40}
CLS = "/Game/LightAwakens/Audio/Classes"
try:
    for n in list(BGM) + list(SFX):
        d = "/Game/LightAwakens/Audio/" + ("BGM" if n in BGM else "SFX")
        if EAL.does_asset_exist(d + "/" + n): raise Exception("asset already exists, not overwriting: " + d + "/" + n)
    # sound classes: SC_LA_Master -> SC_LA_BGM / SC_LA_SFX / SC_LA_UI
    def mk(name):
        p = CLS + "/" + name
        if EAL.does_asset_exist(p): raise Exception("exists: " + p)
        return AT.create_asset(name, CLS, unreal.SoundClass, unreal.SoundClassFactory())
    master = mk("SC_LA_Master"); kids = {k: mk(k) for k in ("SC_LA_BGM", "SC_LA_SFX", "SC_LA_UI")}
    for k, c in kids.items(): c.set_editor_property("parent_class", master)
    master.set_editor_property("child_classes", list(kids.values()))
    for c in [master] + list(kids.values()):
        R["classes"][c.get_path_name()] = {"volume": c.get_editor_property("properties").get_editor_property("volume")}
    # import
    tasks = []
    for n in list(BGM) + list(SFX):
        t = unreal.AssetImportTask()
        t.filename = os.path.join(SRC, n + ".wav"); t.destination_path = "/Game/LightAwakens/Audio/" + ("BGM" if n in BGM else "SFX")
        t.destination_name = n; t.automated = True; t.replace_existing = False; t.save = False
        tasks.append(t)
    AT.import_asset_tasks(tasks)
    for t in tasks:
        n = t.destination_name; p = t.destination_path + "/" + n
        w = unreal.load_asset(p)
        if not isinstance(w, unreal.SoundWave): R["errors"].append("import failed " + p); continue
        bgm = n in BGM
        w.set_editor_property("looping", bgm)
        w.set_editor_property("volume", (BGM if bgm else SFX)[n])
        w.set_editor_property("sound_class_object", kids["SC_LA_BGM"] if bgm else (kids["SC_LA_UI"] if n == "SFX_LA_UI_Click" else kids["SC_LA_SFX"]))
        R["imported"][p] = {"dur": round(w.get_editor_property("duration"), 3), "ch": w.get_editor_property("num_channels"),
                            "sr": w.get_editor_property("sample_rate") if hasattr(w, "sample_rate") else None,
                            "looping": w.get_editor_property("looping"), "volume": w.get_editor_property("volume"),
                            "class": w.get_editor_property("sound_class_object").get_name()}
    for p in list(R["imported"]) + [c.get_path_name().split(".")[0] for c in [master] + list(kids.values())]:
        R.setdefault("saved", {})[p] = EAL.save_asset(p, only_if_is_dirty=False)
except Exception as e:
    import traceback; R["errors"].append(traceback.format_exc())
json.dump(R, open(OUT, "w"), indent=1, default=str)
