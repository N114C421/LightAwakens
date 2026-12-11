# Stage 6A: render exported Blueprint graph JSON (la_6a_graphdump.py) as Unreal-style node diagrams (SVG).
# Stage 5E fix: the Get/Set-b title regex had literal control characters U+0001/U+0002 as its replacement instead of the
# back-references 1 and 2, so any graph with a "Getb..." node became invalid XML (diagram rendered with an error banner).
# Node titles, pins, links and literal values come from the real graphs; only the layout is recomputed
# (left-to-right layers by link depth), because DSL-created graphs have overlapping stored positions.
#   python la_6a_graphsvg.py <data_dir> <out_dir>
import json, os, sys, glob, html, re
from collections import defaultdict

DATA, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)

PIN_COL = {"Exec": "#ffffff", "Boolean": "#930000", "Float": "#8cf04a", "Double": "#8cf04a", "Integer": "#1fe0b0",
           "String": "#f00af0", "Name": "#c891ff", "Text": "#e47ca7", "Vector": "#ffca23", "Transform": "#f08a00",
           "Rotator": "#9eb3ff", "Byte": "#006b5c"}
OBJ_COL, STRUCT_COL, DEF_COL = "#00a8f4", "#0059c9", "#a0a0a0"

def pin_color(t):
    if t in PIN_COL: return PIN_COL[t]
    if "Object Reference" in t or "Class Reference" in t or t.endswith("Reference"): return OBJ_COL
    if "Structure" in t: return STRUCT_COL
    if t.startswith("Enum") or "Enum" in t: return "#006b5c"
    return DEF_COL

def split_camel(s):
    s = re.sub(r"^(Get|Set)(b)(?=[A-Z])", r"\1 \2 ", s)
    s = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", s)
    return s.replace("_", " ").strip()

def title_of(n):
    t = n["type_id"]; last = t.split("|")[-1]
    if t.startswith("AddEvent"):
        nm = last[5:] if last.startswith("Event") else last
        return "Event " + split_camel(nm), "event"
    if t.startswith("|Get") and not n["in"]: return split_camel(last[3:]), "varget"
    if t.startswith("|Set") and len([p for p in n["in"] if p["type"] == "Exec"]) == 1 and not any(p["name"] == "self" for p in n["in"]):
        return "Set " + split_camel(last[3:]), "varset"
    if "Casting|CastTo" in t: return "Cast To " + last[6:], "cast"
    if last == "Branch": return "Branch", "flow"
    if last in ("Delay", "Sequence", "DoOnce", "Gate"): return last, "flow"
    if t.startswith("|") and not n["in"] and n["out"]:
        return split_camel(last), "entry"            # function entry
    pure = not any(p["type"] == "Exec" for p in n["in"] + n["out"])
    nice = {"NOTBoolean": "NOT", "ANDBoolean": "AND", "ORBoolean": "OR", "float<=float": "<=", "int+int": "+",
            "EqualExactly(String)": "== (String)", "Equal(Object)": "== (Object)", "MakeLiteralInt": "Make Literal Int"}
    nm = nice.get(last, split_camel(last))
    return nm, ("pure" if pure else "func")

HEAD = {"event": "#8b1d1d", "func": "#1e4f8f", "pure": "#2f6b3a", "varget": "#2f5d3a", "varset": "#2f5d3a",
        "cast": "#1a5e6e", "flow": "#5a5a5a", "entry": "#5b2d82"}

def short_val(p):
    v = p["value"]
    if not v or p["links"]: return ""
    if p["name"] == "self": return ""
    if v.startswith("/Game/") or v.startswith("/Script/"):
        v = v.split(".")[-1].split("'")[0]
    if p["type"] == "Exec": return ""
    if v in ("0.0", "0.000000", "0", "false", "None") and p["type"] not in ("Boolean",): pass
    return v[:34]

def keep_pin(p, side):
    if p["links"]: return True
    if p["type"] == "Exec": return p["name"] in ("execute", "then", "True", "False") or side == "out"
    if p["name"] in ("OutputDelegate",): return False
    if side == "in": return bool(short_val(p)) and p["name"] != "self"
    return False

def layout(nodes):
    idx = {n["node"]: n for n in nodes}
    succ, pred = defaultdict(set), defaultdict(set)
    for n in nodes:
        for p in n["out"]:
            for l in p["links"]:
                if l["node"] in idx and l["node"] != n["node"]:
                    succ[n["node"]].add(l["node"]); pred[l["node"]].add(n["node"])
    # components
    comp, cid = {}, 0
    for n in nodes:
        if n["node"] in comp: continue
        st = [n["node"]]; comp[n["node"]] = cid
        while st:
            k = st.pop()
            for m in succ[k] | pred[k]:
                if m not in comp: comp[m] = cid; st.append(m)
        cid += 1
    # layer = longest path from sources (cycle-safe by iteration cap)
    layer = {n["node"]: 0 for n in nodes}
    for _ in range(len(nodes)):
        ch = False
        for k in layer:
            for m in succ[k]:
                if layer[m] < layer[k] + 1 and layer[k] + 1 < len(nodes): layer[m] = layer[k] + 1; ch = True
        if not ch: break
    # pull pure/data nodes right next to their first consumer
    for n in nodes:
        k = n["node"]
        if succ[k] and not any(p["type"] == "Exec" for p in n["in"] + n["out"]):
            layer[k] = max(layer[k], min(layer[m] for m in succ[k]) - 1)
    return idx, succ, pred, comp, layer

def node_box(n):
    ins = [p for p in n["in"] if keep_pin(p, "in")]; outs = [p for p in n["out"] if keep_pin(p, "out")]
    t, kind = title_of(n)
    rows = max(len(ins), len(outs), 1)
    def lab(p, side):
        if t == "Branch" and side == "out" and p["name"] in ("then", "else"): return "True" if p["name"] == "then" else "False"
        s = split_camel(p["name"]) if p["type"] != "Exec" or p["name"] not in ("execute", "then") else ""
        v = short_val(p) if side == "in" else ""
        return (s + (" = " + v if v else "")).strip()
    lw = max([len(lab(p, "in")) for p in ins] + [0]); rw = max([len(lab(p, "out")) for p in outs] + [0])
    w = max(150, 7.2 * len(t) + 40, 7 * (lw + rw) + 70)
    return {"t": t, "kind": kind, "ins": ins, "outs": outs, "w": w, "h": 30 + rows * 22 + 8, "lab": lab}

def render(name, nodes, outpath):
    idx, succ, pred, comp, layer = layout(nodes)
    box = {k: node_box(n) for k, n in idx.items()}
    # column widths
    ncol = max(layer.values()) + 1 if layer else 1
    colw = [0] * ncol
    for k, b in box.items(): colw[layer[k]] = max(colw[layer[k]], b["w"])
    colx = [40]
    for i in range(1, ncol): colx.append(colx[-1] + colw[i - 1] + 70)
    pos, ytop = {}, 70
    order_seen = [n["node"] for n in nodes]
    for c in sorted(set(comp.values()), key=lambda c: min(order_seen.index(k) for k in comp if comp[k] == c)):
        ks = [k for k in order_seen if comp[k] == c]
        cols = defaultdict(list)
        for k in ks: cols[layer[k]].append(k)
        hmax = 0
        for li in sorted(cols):
            # order by mean y of predecessors
            def key(k):
                ps = [pos[p][1] for p in pred[k] if p in pos]
                return sum(ps) / len(ps) if ps else order_seen.index(k) * 1.0
            y = ytop
            for k in sorted(cols[li], key=key):
                ps = [pos[p][1] for p in pred[k] if p in pos]
                if ps: y = max(y, min(ps))
                pos[k] = (colx[li] + (colw[li] - box[k]["w"]) / 2 * 0, y)
                y += box[k]["h"] + 26
            hmax = max(hmax, y - ytop)
        ytop += hmax + 50
    W = int(max(colx[-1] + colw[-1] + 60, 900)); H = int(ytop + 20)
    pin_xy = {}
    for k, b in box.items():
        x, y = pos[k]
        for i, p in enumerate(b["ins"]): pin_xy[(k, "in", p["id"]["idx"], p["name"])] = (x + 10, y + 30 + i * 22 + 11)
        for i, p in enumerate(b["outs"]): pin_xy[(k, "out", p["id"]["idx"], p["name"])] = (x + b["w"] - 10, y + 30 + i * 22 + 11)
    def find_in(node, idxv):
        for (k, side, i, nm), xy in pin_xy.items():
            if k == node and side == "in" and i == idxv: return xy
        return None
    S = ['<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d" font-family="Segoe UI, Microsoft JhengHei, sans-serif">' % (W, H, W, H),
         '<defs><pattern id="g" width="16" height="16" patternUnits="userSpaceOnUse"><path d="M16 0H0V16" fill="none" stroke="#2a2a2a" stroke-width="1"/></pattern></defs>',
         '<rect width="100%" height="100%" fill="#1e1e1e"/><rect width="100%" height="100%" fill="url(#g)"/>',
         '<text x="40" y="38" fill="#e8e8e8" font-size="20" font-weight="600">%s</text>' % html.escape(name)]
    # wires
    for k, b in box.items():
        for p in b["outs"]:
            a = pin_xy[(k, "out", p["id"]["idx"], p["name"])]
            for l in p["links"]:
                if l["node"] not in box: continue
                z = find_in(l["node"], l["idx"])
                if not z: continue
                dx = max(60, abs(z[0] - a[0]) / 2)
                col = pin_color(p["type"]); wd = 2.6 if p["type"] == "Exec" else 1.8
                S.append('<path d="M%.1f %.1f C%.1f %.1f %.1f %.1f %.1f %.1f" fill="none" stroke="%s" stroke-width="%.1f" opacity="0.9"/>' %
                         (a[0], a[1], a[0] + dx, a[1], z[0] - dx, z[1], z[0], z[1], col, wd))
    # nodes
    for k, b in box.items():
        x, y = pos[k]; w, h = b["w"], b["h"]
        S.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="7" fill="#151515" fill-opacity="0.94" stroke="#000" stroke-width="1.5"/>' % (x, y, w, h))
        S.append('<path d="M%.1f %.1f h%.1f a7 7 0 0 1 7 7 v19 h-%.1f v-19 a7 7 0 0 1 7 -7z" fill="%s"/>' % (x + 7, y, w - 14, w, HEAD[b["kind"]]))
        S.append('<text x="%.1f" y="%.1f" fill="#fff" font-size="13" font-weight="600">%s</text>' % (x + 10, y + 18, html.escape(b["t"])))
        for i, p in enumerate(b["ins"]):
            px, py = x + 10, y + 30 + i * 22 + 11; col = pin_color(p["type"])
            S.append(pin_shape(px, py, col, p["type"] == "Exec", bool(p["links"])))
            S.append('<text x="%.1f" y="%.1f" fill="#d0d0d0" font-size="11.5">%s</text>' % (px + 10, py + 4, html.escape(b["lab"](p, "in"))))
        for i, p in enumerate(b["outs"]):
            px, py = x + w - 10, y + 30 + i * 22 + 11; col = pin_color(p["type"])
            S.append(pin_shape(px, py, col, p["type"] == "Exec", bool(p["links"])))
            S.append('<text x="%.1f" y="%.1f" fill="#d0d0d0" font-size="11.5" text-anchor="end">%s</text>' % (px - 10, py + 4, html.escape(b["lab"](p, "out"))))
    S.append('</svg>')
    open(outpath, "w", encoding="utf-8").write("\n".join(S))
    return W, H

def pin_shape(x, y, col, ex, filled):
    f = col if filled else "none"
    if ex: return '<path d="M%.1f %.1f l6 0 l5 5 l-5 5 l-6 0z" fill="%s" stroke="%s" stroke-width="1.4"/>' % (x - 5, y - 5, f, col)
    return '<circle cx="%.1f" cy="%.1f" r="4.5" fill="%s" stroke="%s" stroke-width="1.6"/>' % (x, y, f, col)

res = {}
for f in sorted(glob.glob(os.path.join(DATA, "BP_*.json"))):
    base = os.path.basename(f)[:-5]; bp, g = base.split("__")
    nodes = json.load(open(f, encoding="utf-8"))
    res[base] = render("%s  ·  %s" % (bp, g), nodes, os.path.join(OUT, base + ".svg"))
print(json.dumps(res))
