// LightAwakens HD art preprocessor (C# 5 / .NET Framework 4, System.Drawing).
// Run WITHOUT building an exe (a freshly compiled unsigned exe was quarantined by Windows Defender), from the project root:
//   powershell -NoProfile -Command "Add-Type -TypeDefinition (Get-Content -Raw -Encoding utf8 FinalArt\_Pipeline\LAArtPrep.cs) -ReferencedAssemblies System.Drawing,System.Web.Extensions,System.Core; [LAArtPrep]::Main(@('prep','FinalArt\_Pipeline\art_assets.json','FinalArt'))"
// Commands (arguments of [LAArtPrep]::Main):
//   prep    <art_assets.json> <FinalArtRoot> [id ...]   raw PNG -> _Processed/<texture>.png + _Reports/prep_report.json + prep_preview.png
//   check   <png>                                      alpha / size report
//   compare <before.png> <after.png> <out.png> [labelA] [labelB]   side-by-side comparison image
//   testart <dir>                                      writes synthetic test PNGs (pipeline self-test only)
// Rules: never writes outside <FinalArtRoot>/_Processed and _Reports (prep), never touches Unreal assets.
using System;
using System.Collections;
using System.Collections.Generic;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Drawing.Imaging;
using System.Drawing.Text;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Text;
using System.Web.Script.Serialization;

public static class LAArtPrep
{
    // ---------- tiny RGBA image ----------
    public class Img
    {
        public int W, H; public byte[] P; // BGRA
        public Img(int w, int h) { W = w; H = h; P = new byte[w * h * 4]; }
        public int A(int x, int y) { return P[(y * W + x) * 4 + 3]; }
        public static Img Load(string path)
        {
            using (var src = new Bitmap(path))
            {
            // lossless path: 32-bit ARGB PNGs are copied byte-for-byte (DrawImage would round semi-transparent colours via PARGB)
            if (src.PixelFormat == PixelFormat.Format32bppArgb) return FromBitmap(src);
            using (var bmp = new Bitmap(src.Width, src.Height, PixelFormat.Format32bppArgb))
            {
                using (var g = Graphics.FromImage(bmp)) { g.CompositingMode = CompositingMode.SourceCopy; g.DrawImage(src, 0, 0, src.Width, src.Height); }
                return FromBitmap(bmp);
            }
            }
        }
        public static Img FromBitmap(Bitmap bmp)
        {
            var im = new Img(bmp.Width, bmp.Height);
            var d = bmp.LockBits(new Rectangle(0, 0, bmp.Width, bmp.Height), ImageLockMode.ReadOnly, PixelFormat.Format32bppArgb);
            for (int y = 0; y < im.H; y++) System.Runtime.InteropServices.Marshal.Copy(d.Scan0 + y * d.Stride, im.P, y * im.W * 4, im.W * 4);
            bmp.UnlockBits(d); return im;
        }
        public Bitmap ToBitmap()
        {
            var bmp = new Bitmap(W, H, PixelFormat.Format32bppArgb);
            var d = bmp.LockBits(new Rectangle(0, 0, W, H), ImageLockMode.WriteOnly, PixelFormat.Format32bppArgb);
            for (int y = 0; y < H; y++) System.Runtime.InteropServices.Marshal.Copy(P, y * W * 4, d.Scan0 + y * d.Stride, W * 4);
            bmp.UnlockBits(d); return bmp;
        }
        public void Save(string path) { using (var b = ToBitmap()) b.Save(path, ImageFormat.Png); }
        public Img Crop(Rectangle r)
        {
            var o = new Img(r.Width, r.Height);
            for (int y = 0; y < r.Height; y++) Buffer.BlockCopy(P, ((r.Y + y) * W + r.X) * 4, o.P, y * r.Width * 4, r.Width * 4);
            return o;
        }
    }

    // ---------- resampling in premultiplied space (no dark fringes) ----------
    static Img Resize(Img src, int w, int h)
    {
        if (w == src.W && h == src.H) return src;
        using (var s = ToPArgb(src))
        using (var dst = new Bitmap(w, h, PixelFormat.Format32bppPArgb))
        {
            using (var g = Graphics.FromImage(dst))
            using (var ia = new ImageAttributes())
            {
                ia.SetWrapMode(WrapMode.TileFlipXY);
                g.CompositingMode = CompositingMode.SourceCopy;
                g.InterpolationMode = InterpolationMode.HighQualityBicubic;
                g.PixelOffsetMode = PixelOffsetMode.HighQuality;
                g.SmoothingMode = SmoothingMode.HighQuality;
                g.DrawImage(s, new Rectangle(0, 0, w, h), 0, 0, src.W, src.H, GraphicsUnit.Pixel, ia);
            }
            using (var outB = new Bitmap(w, h, PixelFormat.Format32bppArgb))
            {
                using (var g = Graphics.FromImage(outB)) { g.CompositingMode = CompositingMode.SourceCopy; g.DrawImage(dst, 0, 0, w, h); }
                return Img.FromBitmap(outB);
            }
        }
    }
    static Bitmap ToPArgb(Img im)
    {
        var b = im.ToBitmap();
        var p = new Bitmap(im.W, im.H, PixelFormat.Format32bppPArgb);
        using (var g = Graphics.FromImage(p)) { g.CompositingMode = CompositingMode.SourceCopy; g.DrawImage(b, 0, 0, im.W, im.H); }
        b.Dispose(); return p;
    }
    static void Blit(Img dst, Img src, int ox, int oy)
    {
        for (int y = 0; y < src.H; y++)
        {
            int dy = oy + y; if (dy < 0 || dy >= dst.H) continue;
            for (int x = 0; x < src.W; x++)
            {
                int dx = ox + x; if (dx < 0 || dx >= dst.W) continue;
                int si = (y * src.W + x) * 4, di = (dy * dst.W + dx) * 4;
                for (int c = 0; c < 4; c++) dst.P[di + c] = src.P[si + c];
            }
        }
    }

    // ---------- analysis ----------
    static Rectangle Bounds(Img im, int thr)
    {
        int x0 = im.W, y0 = im.H, x1 = -1, y1 = -1;
        for (int y = 0; y < im.H; y++) for (int x = 0; x < im.W; x++)
            if (im.A(x, y) > thr) { if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y; }
        if (x1 < 0) return Rectangle.Empty;
        return new Rectangle(x0, y0, x1 - x0 + 1, y1 - y0 + 1);
    }
    static Dictionary<string, object> AlphaStats(Img im)
    {
        int n = im.W * im.H, transparent = 0, partial = 0;
        for (int i = 0; i < n; i++) { int a = im.P[i * 4 + 3]; if (a == 0) transparent++; else if (a < 255) partial++; }
        var d = new Dictionary<string, object>();
        d["width"] = im.W; d["height"] = im.H;
        d["transparent_pct"] = Math.Round(100.0 * transparent / n, 2);
        d["partial_alpha_pct"] = Math.Round(100.0 * partial / n, 2);
        var b = Bounds(im, 8); d["content_bounds"] = b.IsEmpty ? "empty" : (b.X + "," + b.Y + " " + b.Width + "x" + b.Height);
        return d;
    }
    static int ColDist(byte[] p, int i, int[] c) { return Math.Abs(p[i] - c[0]) + Math.Abs(p[i + 1] - c[1]) + Math.Abs(p[i + 2] - c[2]); }

    // Remove a solid (or fake-checkerboard) background connected to the image border. Returns description or null.
    static string RemoveBackground(Img im, int tol, List<string> warn)
    {
        int n = im.W * im.H, opaque = 0;
        for (int i = 0; i < n; i++) if (im.P[i * 4 + 3] == 255) opaque++;
        if (opaque < n) return null; // already has transparency
        // border colour histogram (quantised)
        var hist = new Dictionary<int, int>();
        Action<int, int> add = (x, y) => { int i = (y * im.W + x) * 4; int k = (im.P[i] >> 3) | ((im.P[i + 1] >> 3) << 5) | ((im.P[i + 2] >> 3) << 10); int v; hist.TryGetValue(k, out v); hist[k] = v + 1; };
        for (int x = 0; x < im.W; x++) { add(x, 0); add(x, im.H - 1); }
        for (int y = 0; y < im.H; y++) { add(0, y); add(im.W - 1, y); }
        int border = 2 * (im.W + im.H);
        var top = hist.OrderByDescending(kv => kv.Value).Take(2).ToList();
        var cols = new List<int[]>();
        int covered = 0;
        foreach (var kv in top)
        {
            if (kv.Value < border * 0.15) continue;
            cols.Add(new int[] { (kv.Key & 31) * 8 + 4, ((kv.Key >> 5) & 31) * 8 + 4, ((kv.Key >> 10) & 31) * 8 + 4 });
            covered += kv.Value;
        }
        if (cols.Count == 0 || covered < border * 0.6) { warn.Add("沒有透明背景，且邊框顏色不一致，無法自動去背（請提供透明 PNG）"); return null; }
        if (cols.Count == 2) warn.Add("偵測到兩種邊框顏色，可能是「假透明棋盤格」，已嘗試一併去除，請檢查預覽圖");
        // flood fill from border
        var mask = new bool[n]; var q = new Queue<int>();
        Func<int, bool> isBg = (i) => { foreach (var c in cols) if (ColDist(im.P, i * 4, c) <= tol) return true; return false; };
        for (int x = 0; x < im.W; x++) { int a = x, b = (im.H - 1) * im.W + x; if (isBg(a)) { mask[a] = true; q.Enqueue(a); } if (isBg(b) && !mask[b]) { mask[b] = true; q.Enqueue(b); } }
        for (int y = 0; y < im.H; y++) { int a = y * im.W, b = y * im.W + im.W - 1; if (isBg(a) && !mask[a]) { mask[a] = true; q.Enqueue(a); } if (isBg(b) && !mask[b]) { mask[b] = true; q.Enqueue(b); } }
        while (q.Count > 0)
        {
            int i = q.Dequeue(), x = i % im.W, y = i / im.W;
            int[] nb = { x > 0 ? i - 1 : -1, x < im.W - 1 ? i + 1 : -1, y > 0 ? i - im.W : -1, y < im.H - 1 ? i + im.W : -1 };
            foreach (int j in nb) if (j >= 0 && !mask[j] && isBg(j)) { mask[j] = true; q.Enqueue(j); }
        }
        int removed = 0;
        for (int i = 0; i < n; i++) if (mask[i]) { im.P[i * 4 + 3] = 0; removed++; }
        // soften the cut edge: opaque pixels touching removed ones that are close to the bg colour get partial alpha
        for (int y = 1; y < im.H - 1; y++) for (int x = 1; x < im.W - 1; x++)
        {
            int i = y * im.W + x; if (mask[i]) continue;
            if (!(mask[i - 1] || mask[i + 1] || mask[i - im.W] || mask[i + im.W])) continue;
            int best = 9999; foreach (var c in cols) best = Math.Min(best, ColDist(im.P, i * 4, c));
            if (best < tol * 3) im.P[i * 4 + 3] = (byte)Math.Max(0, Math.Min(255, 255 * (best - tol) / (2 * tol)));
        }
        return "已自動去背（移除 " + Math.Round(100.0 * removed / n, 1) + "% 邊框相連的背景色）";
    }

    // Spread colour of visible pixels into fully transparent ones (prevents halos with bilinear filtering).
    static void Bleed(Img im, int passes)
    {
        var known = new bool[im.W * im.H];
        for (int i = 0; i < known.Length; i++) known[i] = im.P[i * 4 + 3] > 0;
        for (int p = 0; p < passes; p++)
        {
            var next = (bool[])known.Clone(); bool any = false;
            for (int y = 0; y < im.H; y++) for (int x = 0; x < im.W; x++)
            {
                int i = y * im.W + x; if (known[i]) continue;
                int r = 0, g = 0, b = 0, c = 0;
                for (int dy = -1; dy <= 1; dy++) for (int dx = -1; dx <= 1; dx++)
                {
                    int xx = x + dx, yy = y + dy; if (xx < 0 || yy < 0 || xx >= im.W || yy >= im.H) continue;
                    int j = yy * im.W + xx; if (!known[j]) continue;
                    b += im.P[j * 4]; g += im.P[j * 4 + 1]; r += im.P[j * 4 + 2]; c++;
                }
                if (c > 0) { im.P[i * 4] = (byte)(b / c); im.P[i * 4 + 1] = (byte)(g / c); im.P[i * 4 + 2] = (byte)(r / c); next[i] = true; any = true; }
            }
            known = next; if (!any) break;
        }
    }

    static double SeamError(Img im, string axis)
    {
        double s = 0; int n = 0;
        if (axis.Contains("x")) for (int y = 0; y < im.H; y++) { int a = (y * im.W) * 4, b = (y * im.W + im.W - 1) * 4; for (int c = 0; c < 4; c++) s += Math.Abs(im.P[a + c] - im.P[b + c]); n += 4; }
        if (axis.Contains("y")) for (int x = 0; x < im.W; x++) { int a = x * 4, b = ((im.H - 1) * im.W + x) * 4; for (int c = 0; c < 4; c++) s += Math.Abs(im.P[a + c] - im.P[b + c]); n += 4; }
        return n == 0 ? 0 : Math.Round(s / n, 2);
    }
    // crossfade the last `band` columns into the first ones -> seamless horizontally (output narrower by band)
    static Img SeamBlendX(Img im, int band)
    {
        if (band <= 0 || band * 2 >= im.W) return im;
        var o = new Img(im.W - band, im.H);
        for (int y = 0; y < im.H; y++) for (int x = 0; x < o.W; x++)
        {
            int di = (y * o.W + x) * 4, si = (y * im.W + x) * 4;
            if (x < band)
            {
                double t = (x + 0.5) / band; int wi = (y * im.W + (im.W - band + x)) * 4;
                for (int c = 0; c < 4; c++) o.P[di + c] = (byte)Math.Round(im.P[wi + c] * (1 - t) + im.P[si + c] * t);
            }
            else for (int c = 0; c < 4; c++) o.P[di + c] = im.P[si + c];
        }
        return o;
    }

    // ---------- config helpers ----------
    static string S(Dictionary<string, object> d, string k, string def) { object v; return d.TryGetValue(k, out v) && v != null ? Convert.ToString(v, CultureInfo.InvariantCulture) : def; }
    static int I(Dictionary<string, object> d, string k, int def) { object v; return d.TryGetValue(k, out v) && v != null ? Convert.ToInt32(v, CultureInfo.InvariantCulture) : def; }
    static Dictionary<string, object> D(Dictionary<string, object> d, string k) { object v; return d.TryGetValue(k, out v) ? v as Dictionary<string, object> : null; }
    static int[] Pair(Dictionary<string, object> d, string k) { var a = (ArrayList)d[k]; return new int[] { Convert.ToInt32(a[0]), Convert.ToInt32(a[1]) }; }

    static string FindSource(string root, Dictionary<string, object> a)
    {
        string dir = Path.Combine(root, S(a, "source_dir", S(a, "category", "")));   // optional per-asset source folder (e.g. "Village")
        if (!Directory.Exists(dir)) return null;
        string pat = S(a, "source", "*") + ".png";
        var files = Directory.GetFiles(dir, pat, SearchOption.TopDirectoryOnly).OrderBy(f => f).ToArray();
        return files.Length > 0 ? files[0] : null;
    }

    // Fit one content image into the canvas according to mode. scaleOverride > 0 forces the scale.
    static Img Fit(Img content, int cw, int ch, string fit, int margin, int baseline, double scaleOverride, out double usedScale, Rectangle trimHint)
    {
        usedScale = 1;
        if (fit == "stretch") { usedScale = (double)cw / content.W; return Resize(content, cw, ch); }
        if (fit == "cover")
        {
            double s = Math.Max((double)cw / content.W, (double)ch / content.H); usedScale = s;
            var r = Resize(content, (int)Math.Ceiling(content.W * s), (int)Math.Ceiling(content.H * s));
            return r.Crop(new Rectangle((r.W - cw) / 2, (r.H - ch) / 2, cw, ch));
        }
        if (fit == "none") { var o0 = new Img(cw, ch); Blit(o0, content, (cw - content.W) / 2, (ch - content.H) / 2); return o0; }
        // trim to visible content
        var b = trimHint.IsEmpty ? Bounds(content, 8) : trimHint;
        if (b.IsEmpty) return new Img(cw, ch);
        var c = content.Crop(b);
        double sc = scaleOverride > 0 ? scaleOverride : Math.Min((double)(cw - 2 * margin) / c.W, (double)((fit == "baseline" ? baseline : ch) - margin - (fit == "center" ? margin : 0)) / c.H);
        usedScale = sc;
        int w = Math.Max(1, (int)Math.Round(c.W * sc)), h = Math.Max(1, (int)Math.Round(c.H * sc));
        var rs = Resize(c, w, h);
        var o = new Img(cw, ch);
        int ox = (cw - w) / 2, oy;
        if (fit == "center") oy = (ch - h) / 2;
        else if (fit == "baseline") oy = baseline - h;
        else oy = ch - h; // bottom
        Blit(o, rs, ox, oy);
        return o;
    }

    // ---------- commands ----------
    public static int Main(string[] args)
    {
        try
        {
            if (args.Length == 0) { Console.WriteLine("usage: prep|check|compare|testart ..."); return 1; }
            switch (args[0])
            {
                case "prep": return Prep(args[1], args[2], args.Skip(3).ToList());
                case "check": { var im = Img.Load(args[1]); Console.WriteLine(new JavaScriptSerializer().Serialize(AlphaStats(im))); return 0; }
                case "compare": Compare(args[1], args[2], args[3], args.Length > 4 ? args[4] : "Before", args.Length > 5 ? args[5] : "After"); return 0;
                case "testart": TestArt(args[1]); return 0;
            }
            Console.WriteLine("unknown command"); return 1;
        }
        catch (Exception e) { Console.Error.WriteLine(e.ToString()); return 2; }
    }

    static int Prep(string cfgPath, string root, List<string> only)
    {
        var js = new JavaScriptSerializer { MaxJsonLength = int.MaxValue };
        var cfg = js.Deserialize<Dictionary<string, object>>(File.ReadAllText(cfgPath, Encoding.UTF8));
        var assets = ((ArrayList)cfg["assets"]).Cast<Dictionary<string, object>>().ToList();
        var groups = D(cfg, "groups") ?? new Dictionary<string, object>();
        string outDir = Path.Combine(root, "_Processed"), repDir = Path.Combine(root, "_Reports");
        Directory.CreateDirectory(outDir); Directory.CreateDirectory(repDir);
        var report = new List<object>(); var preview = new List<KeyValuePair<string, Img>>();
        var groupScale = new Dictionary<string, double>();
        // reference items of groups first so their scale can be shared
        var ordered = assets.OrderBy(a => { string g = S(a, "group", ""); var gd = g != "" ? D(groups, g) : null; return gd != null && S(gd, "reference", "") == S(a, "id", "") ? 0 : 1; }).ToList();
        int ok = 0, missing = 0, failed = 0;
        foreach (var a in ordered)
        {
            string id = S(a, "id", ""); if (only.Count > 0 && !only.Contains(id)) continue;
            var r = new Dictionary<string, object>(); r["id"] = id; var warn = new List<string>(); r["warnings"] = warn;
            string src = FindSource(root, a);
            if (src == null) { r["status"] = "missing"; r["expected"] = Path.Combine(S(a, "category", ""), S(a, "source", "") + ".png"); missing++; report.Add(r); continue; }
            try
            {
                r["source"] = src;
                var im = Img.Load(src); r["source_stats"] = AlphaStats(im);
                string alpha = S(a, "alpha", "optional");
                // auto background removal only where transparency is required (opaque tiles / far backgrounds are left alone)
                string bg = (alpha == "required" && S(a, "remove_background", "auto") != "none") ? RemoveBackground(im, I(a, "bg_tolerance", 36), warn) : null;
                if (bg != null) r["background"] = bg;
                var st = AlphaStats(im);
                if (alpha == "required" && (double)st["transparent_pct"] < 0.5) warn.Add("此素材需要透明背景，但幾乎沒有透明像素");
                if (alpha == "opaque" && (double)st["transparent_pct"] > 0.5) warn.Add("此素材應為不透明，但含有透明像素（遊戲中可能露出縫隙）");
                int[] canvas = Pair(a, "canvas"); int cw = canvas[0], ch = canvas[1];
                string fit = S(a, "fit", "stretch"); int margin = I(a, "margin", 0), baseline = I(a, "baseline", ch);
                string kind = S(a, "kind", "sprite"), group = S(a, "group", "");
                Img outImg; int frames = 1; double used;
                if (kind == "sheet" && fit == "none")
                {
                    // passthrough: art already delivered on the exact grid -> validate only, no resampling
                    var fr = D(a, "frames"); int count = I(fr, "count", 1);
                    if (im.W != cw * count || im.H != ch) throw new Exception("passthrough sheet must be exactly " + (cw * count) + "x" + ch + ", got " + im.W + "x" + im.H);
                    for (int k = 0; k < count; k++)
                    {
                        var b = Bounds(im.Crop(new Rectangle(k * cw, 0, cw, ch)), 8);
                        if (b.IsEmpty) { warn.Add("影格 " + k + " 是空白的"); continue; }
                        if (b.X == 0 || b.Y == 0 || b.Right == cw || b.Bottom == ch) warn.Add("影格 " + k + " 內容碰到格子邊緣，可能被裁切");
                    }
                    outImg = im; frames = count; r["scale"] = 1.0;
                }
                else if (kind == "sheet")
                {
                    var fr = D(a, "frames"); int cols = I(fr, "cols", 1), rows = I(fr, "rows", 1), count = I(fr, "count", cols * rows);
                    int cellW = im.W / cols, cellH = im.H / rows;
                    if (im.W % cols != 0 || im.H % rows != 0) warn.Add("Sprite Sheet 尺寸 " + im.W + "x" + im.H + " 無法被 " + cols + "x" + rows + " 整除，已向下取整切割");
                    var cells = new List<Img>(); var bnds = new List<Rectangle>();
                    for (int k = 0; k < count; k++) { var cell = im.Crop(new Rectangle((k % cols) * cellW, (k / cols) * cellH, cellW, cellH)); cells.Add(cell); bnds.Add(Bounds(cell, 8)); }
                    if (bnds.Any(b => b.IsEmpty)) warn.Add("有空白影格，請確認 frames.cols/rows/count 設定");
                    // shared scale: from group reference (content_height) or from the tallest frame of this sheet
                    double sc;
                    if (group != "" && groupScale.ContainsKey(group)) sc = groupScale[group];
                    else
                    {
                        var gd = group != "" ? D(groups, group) : null;
                        int targetH = gd != null ? I(gd, "content_height", baseline - margin) : baseline - margin;
                        int maxH = bnds.Where(b => !b.IsEmpty).Select(b => b.Height).DefaultIfEmpty(1).Max();
                        int maxW = bnds.Where(b => !b.IsEmpty).Select(b => b.Width).DefaultIfEmpty(1).Max();
                        sc = Math.Min((double)targetH / maxH, (double)(cw - 2 * Math.Max(margin, 2)) / maxW);
                        if (group != "") groupScale[group] = sc;
                    }
                    r["scale"] = Math.Round(sc, 4);
                    string alignX = S(a, "align_x", "cell");
                    outImg = new Img(cw * count, ch); frames = count;
                    for (int k = 0; k < count; k++)
                    {
                        var b = bnds[k]; if (b.IsEmpty) continue;
                        var c = cells[k].Crop(b);
                        int w = Math.Max(1, (int)Math.Round(c.W * sc)), h = Math.Max(1, (int)Math.Round(c.H * sc));
                        var rs = Resize(c, w, h);
                        int ox = alignX == "bbox" ? (cw - w) / 2 : (int)Math.Round(cw / 2.0 + ((b.X + b.Width / 2.0) - cellW / 2.0) * sc - w / 2.0);
                        int oy = baseline - h;
                        if (ox < 0 || ox + w > cw || oy < 0) warn.Add("影格 " + k + " 超出畫布（已裁切），請檢查角色是否在格子中央");
                        Blit(outImg, rs, k * cw + ox, oy);
                    }
                }
                else if (fit == "none")
                {
                    // passthrough for single images delivered at the exact canvas size: validate only, no resampling
                    if (im.W != cw || im.H != ch) throw new Exception("passthrough image must be exactly " + cw + "x" + ch + ", got " + im.W + "x" + im.H);
                    var b = Bounds(im, 8);
                    if (b.IsEmpty) warn.Add("圖片是空白的");
                    outImg = im; r["scale"] = 1.0;
                    r["content_bbox"] = new int[] { b.X, b.Y, b.Width, b.Height };
                    string seam = S(a, "seamless", "");
                    if (seam != "") { r["seam_error"] = SeamError(outImg, seam); if ((double)r["seam_error"] > 12) warn.Add("左右/上下邊緣差異 " + r["seam_error"] + "（>12），拼接處可能看得出接縫"); }
                }
                else
                {
                    var src2 = im;
                    string seam = S(a, "seamless", "");
                    if (kind == "tile" && seam.Contains("x") && I(a, "seam_blend", 0) > 0) src2 = SeamBlendX(im, I(a, "seam_blend", 0) * im.W / cw);
                    double force = (group != "" && groupScale.ContainsKey(group) && fit != "stretch" && fit != "cover") ? groupScale[group] : 0;
                    outImg = Fit(src2, cw, ch, fit, margin, baseline, force, out used, Rectangle.Empty);
                    if (group != "" && !groupScale.ContainsKey(group)) groupScale[group] = used;
                    r["scale"] = Math.Round(used, 4);
                    if (seam != "") { r["seam_error"] = SeamError(outImg, seam); if ((double)r["seam_error"] > 12) warn.Add("左右/上下邊緣差異 " + r["seam_error"] + "（>12），拼接處可能看得出接縫"); }
                }
                Bleed(outImg, 16);
                string outPath = Path.Combine(outDir, S(a, "texture", id) + ".png");
                outImg.Save(outPath);
                r["output"] = outPath; r["output_size"] = outImg.W + "x" + outImg.H; r["frames"] = frames; r["frame_size"] = cw + "x" + ch;
                r["status"] = warn.Count > 0 ? "ok_with_warnings" : "ok"; ok++;
                preview.Add(new KeyValuePair<string, Img>(id, outImg));
            }
            catch (Exception e) { r["status"] = "error"; r["error"] = e.Message; failed++; }
            report.Add(r);
        }
        var rep = new Dictionary<string, object>();
        rep["time"] = DateTime.Now.ToString("s"); rep["processed"] = ok; rep["missing"] = missing; rep["failed"] = failed; rep["items"] = report;
        File.WriteAllText(Path.Combine(repDir, "prep_report.json"), js.Serialize(rep), new UTF8Encoding(false));
        if (preview.Count > 0) Preview(preview, Path.Combine(repDir, "prep_preview.png"));
        Console.WriteLine("processed=" + ok + " missing=" + missing + " failed=" + failed);
        return failed > 0 ? 3 : 0;
    }

    static void Checker(Graphics g, Rectangle r, int cell)
    {
        using (var a = new SolidBrush(Color.FromArgb(60, 60, 72))) using (var b = new SolidBrush(Color.FromArgb(90, 90, 102)))
            for (int y = r.Top; y < r.Bottom; y += cell) for (int x = r.Left; x < r.Right; x += cell)
                g.FillRectangle((((x - r.Left) / cell + (y - r.Top) / cell) % 2 == 0) ? a : b, x, y, Math.Min(cell, r.Right - x), Math.Min(cell, r.Bottom - y));
    }
    static void Preview(List<KeyValuePair<string, Img>> items, string path)
    {
        int box = 300, cols = 4, cellH = box + 40;
        int rows = (items.Count + cols - 1) / cols;
        using (var bmp = new Bitmap(cols * (box + 20), rows * cellH + 10))
        using (var g = Graphics.FromImage(bmp))
        using (var f = new Font("Microsoft JhengHei", 13, FontStyle.Bold, GraphicsUnit.Pixel))
        {
            g.Clear(Color.FromArgb(24, 26, 40)); g.InterpolationMode = InterpolationMode.HighQualityBicubic; g.TextRenderingHint = TextRenderingHint.AntiAliasGridFit;
            for (int i = 0; i < items.Count; i++)
            {
                var im = items[i].Value; double s = Math.Min((double)box / im.W, (double)box / im.H);
                int w = (int)(im.W * s), h = (int)(im.H * s), x = (i % cols) * (box + 20) + 10 + (box - w) / 2, y = (i / cols) * cellH + 10 + (box - h) / 2;
                var r = new Rectangle(x, y, w, h); Checker(g, r, 8);
                using (var b = im.ToBitmap()) g.DrawImage(b, r);
                using (var p = new Pen(Color.FromArgb(120, 255, 255, 255))) g.DrawRectangle(p, r);
                g.DrawString(items[i].Key + "  " + im.W + "x" + im.H, f, Brushes.White, (i % cols) * (box + 20) + 10, (i / cols) * cellH + box + 14);
            }
            bmp.Save(path, ImageFormat.Png);
        }
    }

    static void Compare(string a, string b, string outPath, string la, string lb)
    {
        var A = Img.Load(a); var B = Img.Load(b);
        int w = Math.Max(A.W, B.W), h = Math.Max(A.H, B.H), pad = 30;
        using (var bmp = new Bitmap(w * 2 + 10, h + pad))
        using (var g = Graphics.FromImage(bmp))
        using (var f = new Font("Microsoft JhengHei", 16, FontStyle.Bold, GraphicsUnit.Pixel))
        {
            g.Clear(Color.FromArgb(24, 26, 40));
            using (var ba = A.ToBitmap()) g.DrawImage(ba, 0, pad, A.W, A.H);
            using (var bb = B.ToBitmap()) g.DrawImage(bb, w + 10, pad, B.W, B.H);
            g.DrawString(la, f, Brushes.White, 4, 4); g.DrawString(lb, f, Brushes.White, w + 14, 4);
            bmp.Save(outPath, ImageFormat.Png);
        }
        Console.WriteLine("compare written: " + outPath);
    }

    // synthetic images used only to self-test the pipeline (never imported into the game)
    static void TestArt(string dir)
    {
        Directory.CreateDirectory(dir);
        using (var f = new Font("Arial", 40, FontStyle.Bold, GraphicsUnit.Pixel))
        {
            // 4-frame sheet on a solid green background (tests auto background removal + slicing + shared baseline)
            using (var bmp = new Bitmap(4 * 300, 600)) using (var g = Graphics.FromImage(bmp))
            {
                g.Clear(Color.FromArgb(0, 200, 0)); g.SmoothingMode = SmoothingMode.AntiAlias;
                for (int k = 0; k < 4; k++)
                {
                    int bob = (k % 2) * 12;
                    g.FillEllipse(Brushes.SteelBlue, k * 300 + 90, 60 + bob, 120, 120);
                    g.FillRectangle(Brushes.Navy, k * 300 + 80, 170 + bob, 140, 300 - bob);
                    g.FillRectangle(Brushes.Gold, k * 300 + 215, 300, 30, 50);
                    g.DrawString((k + 1).ToString(), f, Brushes.White, k * 300 + 130, 250);
                }
                bmp.Save(Path.Combine(dir, "TEST_Player_Idle_Sheet.png"), ImageFormat.Png);
            }
            // transparent prop with margins (tests trim + bottom alignment)
            using (var bmp = new Bitmap(500, 700, PixelFormat.Format32bppArgb)) using (var g = Graphics.FromImage(bmp))
            {
                g.Clear(Color.Transparent); g.SmoothingMode = SmoothingMode.AntiAlias;
                g.FillRectangle(Brushes.DimGray, 230, 200, 40, 420); g.FillEllipse(Brushes.Orange, 180, 110, 140, 140);
                g.DrawString("LAMP", f, Brushes.White, 190, 640);
                bmp.Save(Path.Combine(dir, "TEST_Lantern_Off.png"), ImageFormat.Png);
            }
            // horizontal tile with a deliberate seam (tests seam check)
            using (var bmp = new Bitmap(512, 256)) using (var g = Graphics.FromImage(bmp))
            {
                using (var lg = new LinearGradientBrush(new Rectangle(0, 0, 512, 256), Color.SaddleBrown, Color.DarkOliveGreen, 0f)) g.FillRectangle(lg, 0, 0, 512, 256);
                g.FillRectangle(Brushes.ForestGreen, 0, 0, 512, 40); g.DrawString("TILE", f, Brushes.White, 200, 120);
                bmp.Save(Path.Combine(dir, "TEST_Ground_Top.png"), ImageFormat.Png);
            }
        }
        Console.WriteLine("test art written to " + dir);
    }
}
