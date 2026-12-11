# Stage 6A2: read-only byte search of the freshly cooked Windows content (UnrealPak -Extract output of a build) for player-visible names.
# usage: py la_6a2_cookscan.py <extracted pak dir> <out.json>. Counts UTF-16LE and UTF-8 occurrences per file of each name. usage: py la_6a2_cookscan.py -> _Reports/cookscan6a2.json
import os, json, sys
ROOT = sys.argv[1]
OUT = sys.argv[2]
NAMES = ["燈火守護者", "失光村莊", "讓最後的火種", "喚光", "永夜之村", "重生點", "用光明點亮黑暗", "沉睡森林", "Checkpoint", "CHECKPOINT", "checkpoint"]
res = {"root": ROOT, "files_scanned": 0, "hits": {n: {} for n in NAMES}}
for dp, dn, fn in os.walk(ROOT):
    for f in fn:
        pass  # scan every extracted file
        p = os.path.join(dp, f); b = open(p, "rb").read(); res["files_scanned"] += 1
        rel = os.path.relpath(p, ROOT).replace(os.sep, "/")
        for n in NAMES:
            u16 = b.count(n.encode("utf-16-le")); u8 = b.count(n.encode("utf-8"))
            if u16 or u8: res["hits"][n][rel] = {"utf16": u16, "utf8": u8}
res["summary"] = {n: {"files": len(v), "utf16": sum(x["utf16"] for x in v.values()), "utf8": sum(x["utf8"] for x in v.values())} for n, v in res["hits"].items()}
json.dump(res, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
