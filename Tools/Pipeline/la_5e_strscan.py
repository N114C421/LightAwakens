# Stage 5E copy of la_5d_strscan.py: also accepts whitespace such as the full-width space U+3000 (the 5D version
# rejected any string containing it, which hid WBP_LA_HUD.HelpLabel), and matches ASCII "esc"/"pause" words.
# Stage 5D: read-only scan of serialized FStrings (UTF-16 with CJK, or ASCII containing given words) in all assets.
# usage: python la_5d_strscan.py <ContentDir> <out.json>
import os, re, struct, sys, json
root, out = sys.argv[1], sys.argv[2]
words = re.compile(r'checkpoint|light awakens|esc|pause', re.I)
res = {}
for dp, dn, fn in os.walk(root):
    for f in fn:
        if not f.endswith(('.uasset', '.umap')): continue
        p = os.path.join(dp, f); b = open(p, 'rb').read(); found = []
        for i in range(0, len(b) - 4):
            n = struct.unpack_from('<i', b, i)[0]
            if -400 < n < -1:                       # UTF-16 FString
                L = -n * 2; s = b[i+4:i+4+L]
                if len(s) == L and s[-2:] == b'\0\0':
                    try: t = s[:-2].decode('utf-16-le')
                    except Exception: continue
                    if re.search('[　-鿿＀-￯]', t) and all(c.isprintable() or c.isspace() for c in t):
                        found.append(t)
            elif 4 < n < 300:                       # ANSI FString
                s = b[i+4:i+4+n]
                if len(s) == n and s[-1:] == b'\0' and words.search(s.decode('latin1')) and all(32 <= c < 127 for c in s[:-1]) and b' ' in s:
                    found.append(s[:-1].decode())
        if found:
            u = []
            [u.append(x) for x in found if x not in u]
            res[os.path.relpath(p, root).replace(os.sep, '/')] = u
json.dump(res, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(len(res), 'files')
