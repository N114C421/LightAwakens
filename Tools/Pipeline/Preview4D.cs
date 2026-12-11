// Stage 4D preview composer (System.Drawing). Builds FinalArt/Preview/Forest_Parallax_Layers.png and the five
// Forest_Stage4D_*.png sheets. The layer sheet's camera panels are COMPOSITES rendered from the source PNGs with the exact
// BP_LA_ParallaxBackground formula (not PIE captures); every other image is a HighResShot PIE capture (_Reports/shots).
// Measured numbers come from _Reports/parallax_test4d_out.json and monitor4d_run3_extremes.json / monitor4d_run2_level1_transition.json.
using System;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Drawing.Imaging;
using System.Drawing.Text;
using System.IO;

public static class Preview4D
{
    static Font F(float s, bool b = false) { return new Font("Microsoft JhengHei", s, b ? FontStyle.Bold : FontStyle.Regular, GraphicsUnit.Pixel); }
    static readonly Color BG = Color.FromArgb(18, 22, 44), PANEL = Color.FromArgb(30, 36, 66), INK = Color.FromArgb(235, 232, 220), DIM = Color.FromArgb(150, 156, 185),
        GOLD = Color.FromArgb(255, 214, 120), CYAN = Color.FromArgb(120, 220, 255), RED = Color.FromArgb(255, 110, 90), GREEN = Color.FromArgb(140, 230, 150);
    static Graphics G(Bitmap b)
    {
        var g = Graphics.FromImage(b); g.InterpolationMode = InterpolationMode.HighQualityBicubic; g.SmoothingMode = SmoothingMode.AntiAlias;
        g.TextRenderingHint = TextRenderingHint.AntiAliasGridFit; g.PixelOffsetMode = PixelOffsetMode.Half; return g;
    }
    static void Text(Graphics g, string s, float x, float y, float size = 14, Color? c = null, bool bold = false)
    { using (var b = new SolidBrush(c ?? INK)) g.DrawString(s, F(size, bold), b, x, y); }
    static Bitmap Canvas(int w, int h, string title, string sub, out Graphics g)
    {
        var bmp = new Bitmap(w, h, PixelFormat.Format32bppArgb); g = G(bmp); g.Clear(BG);
        Text(g, title, 24, 14, 26, INK, true); Text(g, sub, 26, 52, 15, DIM); return bmp;
    }
    static void Checker(Graphics g, Rectangle r)
    {
        using (var br = new SolidBrush(PANEL)) g.FillRectangle(br, r);
        using (var hb = new HatchBrush(HatchStyle.LargeCheckerBoard, Color.FromArgb(40, 48, 84), PANEL)) g.FillRectangle(hb, r);
    }
    static Bitmap Load(string p) { using (var im = Image.FromFile(p)) return new Bitmap(im); }

    // ---- BP parameters (CDO defaults of BP_LA_ParallaxBackground, actor at the initial camera (-400, 160)) ----
    class Layer { public string Name; public Bitmap Img; public float P, OffX, OffZ, TileW, TileH, Scale, Fill; public int N, FillRow; }
    const float C0X = -400f, C0Z = 160f;

    // render the three layers as seen by a camera at (cx, cz) with visible half extents (1000, hh) into dst
    static void Composite(Graphics g, Layer[] layers, float cx, float cz, float hh, Rectangle dst)
    {
        float k = dst.Width / 2000f;
        g.SetClip(dst);
        using (var br = new SolidBrush(Color.Magenta)) g.FillRectangle(br, dst);   // any uncovered pixel would show magenta
        foreach (var L in layers)
        {
            float lx = C0X + L.OffX + (cx - C0X) * (1 - L.P), lz = C0Z + L.OffZ + (cz - C0Z) * (1 - L.P);
            float w = L.TileW * L.Scale, h = L.TileH * L.Scale;
            for (int i = 0; i < L.N; i++)
            {
                float tx = lx + (i + 0.5f) * w - L.N * w * 0.5f;
                Func<float, float> SX = x => dst.X + (x - (cx - 1000f)) * k;
                Func<float, float> SY = z => dst.Y + ((cz + hh) - z) * k;
                var r = RectangleF.FromLTRB(SX(tx - w / 2), SY(lz + h / 2), SX(tx + w / 2) + 0.5f, SY(lz - h / 2));
                g.DrawImage(L.Img, r, new RectangleF(0, 0, L.Img.Width, L.Img.Height), GraphicsUnit.Pixel);
                if (L.Fill > 0)
                {
                    var fr = RectangleF.FromLTRB(SX(tx - w / 2), SY(lz - h / 2 + 1), SX(tx + w / 2) + 0.5f, SY(lz - h / 2 - L.Fill));
                    g.DrawImage(L.Img, fr, new RectangleF(0, L.FillRow, L.Img.Width, 16), GraphicsUnit.Pixel);
                }
            }
        }
        g.ResetClip();
        using (var p = new Pen(GOLD, 2)) g.DrawRectangle(p, dst);
    }

    public static string Run(string root)
    {
        string bgDir = Path.Combine(root, "FinalArt", "_Processed"), outDir = Path.Combine(root, "FinalArt", "Preview"), shots = Path.Combine(root, "FinalArt", "_Reports", "shots");
        var far = new Layer { Name = "Far", Img = Load(Path.Combine(bgDir, "T_LA_HD_Forest_BG_Far.png")), P = 0.10f, OffX = 197, OffZ = 13, TileW = 2560, TileH = 1600, Scale = 1.1f, N = 1 };
        var mid = new Layer { Name = "Mid", Img = Load(Path.Combine(bgDir, "T_LA_HD_Forest_BG_Mid.png")), P = 0.35f, OffX = 689, OffZ = 91, TileW = 2048, TileH = 1024, Scale = 1, N = 2, Fill = 1200, FillRow = 1000 };
        var near = new Layer { Name = "Near", Img = Load(Path.Combine(bgDir, "T_LA_HD_Forest_BG_Near.png")), P = 0.65f, OffX = 1279, OffZ = 13, TileW = 2048, TileH = 1024, Scale = 1, N = 3, Fill = 1200, FillRow = 1000 };
        var layers = new[] { far, mid, near };

        // ================= Forest_Parallax_Layers =================
        {
            Graphics g; var bmp = Canvas(1520, 1270, "Forest_Parallax_Layers — 沉睡森林三層視差背景（BP_LA_ParallaxBackground）",
                "PPUU 1、Center Center、無碰撞、Unlit；Far 不透明（OpaqueUnlit），Mid / Near 半透明（TranslucentUnlit，X Wrap / Y Clamp）；Trilinear＋Mipmap；透明像素已做邊緣色延伸", out g);
            int y = 92;
            Text(g, "來源素材（FinalArt/Backgrounds → _Processed，可見像素與原圖逐位元相同）", 30, y, 16, GOLD, true); y += 28;
            var infos = new[] {
                Tuple.Create(far, "Far 遠景  2560×1600 RGB", "p = 0.10｜Y −900｜排序 −50｜1 張 × 縮放 1.1（2816×1760 UU）"),
                Tuple.Create(mid, "Mid 中景  2048×1024 RGBA", "p = 0.35｜Y −700｜排序 −40｜2 張（4096 UU）＋ 底部延伸 1200 UU"),
                Tuple.Create(near, "Near 近景  2048×1024 RGBA", "p = 0.65｜Y −500｜排序 −30｜3 張（6144 UU）＋ 底部延伸 1200 UU") };
            int x = 30;
            foreach (var t in infos)
            {
                var im = t.Item1.Img; float s = 460f / im.Width; var r = new Rectangle(x, y, 460, (int)(im.Height * s));
                Checker(g, r); g.DrawImage(im, r); using (var p = new Pen(GOLD, 1.5f)) g.DrawRectangle(p, r);
                Text(g, t.Item2, x, y + 300, 14, INK, true); Text(g, t.Item3, x, y + 320, 12, DIM);
                x += 490;
            }
            Text(g, "Mid / Near 左右接縫差 0（無縫）；底部第 980–1023 行為均勻純色 → 延伸帶取第 1000–1015 行（只延伸純色，不拉伸樹林）。", 30, y + 344, 13, DIM);
            y += 380;
            Text(g, "合成示意：依 BP 公式（Layer = Init + (Cam − InitCam) × (1 − p)）由素材合成，非 PIE 截圖。畫面 2000×1125 UU（16:9）；洋紅色 = 未覆蓋（本圖中沒有出現）", 30, y, 16, GOLD, true); y += 30;
            var cams = new[] { Tuple.Create(-618f, 94f, "攝影機 X −618（左牆極限）"), Tuple.Create(1700f, 94f, "攝影機 X 1700（中段）"), Tuple.Create(3754f, 94f, "攝影機 X 3754（右牆極限）") };
            x = 30;
            foreach (var c in cams)
            {
                var r = new Rectangle(x, y, 470, (int)(470 * 1125f / 2000f));
                Composite(g, layers, c.Item1, c.Item2, 562.5f, r);
                Text(g, c.Item3, x, r.Bottom + 6, 14, INK, true);
                float d = c.Item1 - (-618f);
                Text(g, string.Format("相對左牆畫面的水平位移：Far {0:0}、Mid {1:0}、Near {2:0} UU", -0.10f * d, -0.35f * d, -0.65f * d), x, r.Bottom + 26, 12, DIM);
                x += 490;
            }
            y += 265 + 56;
            var tall = new[] { Tuple.Create(1950f, 807f, "4:3｜最高點（Platform_5 跳躍，攝影機 Z 807）"), Tuple.Create(2480f, -178f, "4:3｜最低點（深坑墜落，攝影機 Z −178）") };
            x = 30;
            foreach (var c in tall)
            {
                var r = new Rectangle(x, y, 330, 248);
                Composite(g, layers, c.Item1, c.Item2, 750f, r);
                Text(g, c.Item3, x, r.Bottom + 6, 13, INK, true);
                x += 360;
            }
            // tables
            int tx = 760, ty = y;
            Text(g, "PIE 實測視差比例（la_4d_parallax_test.py，747 幀，實際輸入）", tx, ty, 15, GOLD, true); ty += 26;
            string[] hdr = { "層", "設定 p", "畫面捲動 X", "畫面捲動 Z", "公式殘差", "Y 變化" };
            int[] cw = { 60, 80, 110, 110, 100, 80 };
            float cx0 = tx; for (int i = 0; i < hdr.Length; i++) { Text(g, hdr[i], cx0, ty, 13, DIM, true); cx0 += cw[i]; }
            ty += 22;
            foreach (var row in new[] { new[] { "Far", "0.10", "0.1000", "0.1000", "0.0 UU", "0" }, new[] { "Mid", "0.35", "0.3500", "0.3500", "0.0 UU", "0" }, new[] { "Near", "0.65", "0.6500", "0.6500", "0.0 UU", "0" } })
            { cx0 = tx; for (int i = 0; i < row.Length; i++) { Text(g, row[i], cx0, ty, 13, i == 2 || i == 3 ? GREEN : INK); cx0 += cw[i]; } ty += 20; }
            Text(g, "右移：攝影機 +665.1 → Far +598.6／Mid +432.3／Near +232.8 UU（世界座標）", tx, ty + 4, 12, DIM); ty += 20;
            Text(g, "瞬移 +1977.9 與死亡重生 −2100.0 時比例相同（無錯位）；跳躍 Z 比例同樣正確", tx, ty + 4, 12, DIM); ty += 34;
            Text(g, "覆蓋最小邊距（la_4d_monitor.py，攝影機實際到達 X −618～3754、Z −178～807）", tx, ty, 15, GOLD, true); ty += 26;
            string[] h2 = { "層", "目前 1145×528", "16:9", "4:3" }; int[] c2 = { 60, 150, 150, 150 };
            cx0 = tx; for (int i = 0; i < h2.Length; i++) { Text(g, h2[i], cx0, ty, 13, DIM, true); cx0 += c2[i]; }
            ty += 22;
            foreach (var row in new[] { new[] { "Far", "189.2（左）", "189.2（左）", "78.3（上）" }, new[] { "Mid", "282.7（左）", "282.7（左）", "282.7（左）" }, new[] { "Near", "650.9（右）", "650.9（右）", "650.9（右）" } })
            { cx0 = tx; for (int i = 0; i < row.Length; i++) { Text(g, row[i], cx0, ty, 13, i > 0 ? GREEN : INK); cx0 += c2[i]; } ty += 20; }
            Text(g, "單位 UU，> 0 表示背景邊緣在畫面外；Mid / Near 上方為透明（露出 Far），只檢查左右與底部。", tx, ty + 4, 12, DIM); ty += 20;
            Text(g, "BP 使用的攝影機位置與實際渲染攝影機差 0.0（Tick Group = PostUpdateWork，無一幀延遲）。", tx, ty + 4, 12, DIM);
            y += 330;
            Text(g, "圖層順序（前 → 後）：主角（Y 0，排序 10）→ 火種（2）→ 地形（Masked，Y 0 寫入深度）→ 路燈／出口（0）→ 光暈（−1）→ Near（−30）→ Mid（−40）→ Far（不透明，−50）", 30, y, 14, INK);
            Text(g, "舊 LA_Background（S_LA_Background，Y −400）保留於關卡中，已設為不可見（Hidden in Game + Visible False），可隨時恢復；L_Village 未修改。", 30, y + 24, 14, INK);
            bmp.Save(Path.Combine(outDir, "Forest_Parallax_Layers.png"), ImageFormat.Png); g.Dispose(); bmp.Dispose();
        }
        // ================= PIE sheets =================
        Sheet(Path.Combine(outDir, "Forest_Stage4D_Start.png"), "Forest_Stage4D_Start — 起點", Path.Combine(shots, "f4d_start.png"),
            new[] { "攝影機 (−400, 94)：PIE 開始後原地站立（初始攝影機記錄於 BeginPlay：(−400, 160)，落地後 Δz = −66）。",
                    "左牆外側同樣被三層背景覆蓋，無空白；主角、路燈、火種、平台清楚可辨；背景整體亮度低於可互動物件。",
                    "Near 樹冠上的細直條紋為原圖（程序生成剪影）本身的紋理，非匯入或壓縮造成。" });
        Sheet(Path.Combine(outDir, "Forest_Stage4D_Middle.png"), "Forest_Stage4D_Middle — 中段（已點亮 Lantern_2）", Path.Combine(shots, "f4d_middle.png"),
            new[] { "攝影機 (1080, 94)：以實際遊玩撿火種並按互動點亮 Lantern_2（la_4b_props.py light）。",
                    "光暈位於主角後方、Near / Mid / Far 前方（排序 −1 > −30）；Pit_A 坑底、尖刺、平台與火種皆清楚。" });
        Sheet(Path.Combine(outDir, "Forest_Stage4D_HighPlatform.png"), "Forest_Stage4D_HighPlatform — 最高平台 Platform_5", Path.Combine(shots, "f4d_high.png"),
            new[] { "攝影機 (1950, 630)：站在最高平台（頂 Z 568）。Far 夜空完整覆蓋畫面上緣；Mid / Near 樹林隨攝影機上升而相對下移（視差）。",
                    "PIE 實測跳到最高時攝影機 Z 807，4:3 畫面上緣仍有 78.3 UU 邊距。" });
        Sheet(Path.Combine(outDir, "Forest_Stage4D_Pit.png"), "Forest_Stage4D_Pit — 坑底（Pit_A）", Path.Combine(shots, "f4d_pit.png"),
            new[] { "攝影機 (700, −66)：站在可站立的 Pit_A 坑底。畫面下方由 Mid / Near 底部延伸帶（原圖底緣純色）填滿，無縫、無空白。",
                    "深坑 Pit_B 為死亡坑無法站立截圖；監測器記錄墜落死亡時攝影機最低 Z −178，三層在 16:9 / 4:3 下仍完全覆蓋。" });
        Sheet(Path.Combine(outDir, "Forest_Stage4D_Goal.png"), "Forest_Stage4D_Goal — 出口", Path.Combine(shots, "f4d_goal.png"),
            new[] { "攝影機 (3450, 94)：出口（ForestGate 關閉狀態）與右牆。右牆外側背景同樣覆蓋（右牆極限攝影機 X 3754 時 Near 邊距 650.9 UU）。",
                    "左下粉紅色為深坑底部的尖刺死亡區（4B 素材，未更動）。" });
        return "ok";
    }
    static void Sheet(string outPath, string title, string shot, string[] lines)
    {
        Graphics g; var bmp = Canvas(1145 + 60, 96 + 528 + 30 + lines.Length * 24 + 20, title, "PIE 實機畫面（HighResShot 1145×528，僅含 3D 場景；HUD 為 UMG 疊加層，不在此截圖內）", out g);
        using (var im = Image.FromFile(shot)) g.DrawImage(im, new Rectangle(30, 96, 1145, 528));
        using (var p = new Pen(GOLD, 2)) g.DrawRectangle(p, 30, 96, 1145, 528);
        int y = 96 + 528 + 12;
        foreach (var s in lines) { Text(g, s, 30, y, 15); y += 24; }
        bmp.Save(outPath, ImageFormat.Png); g.Dispose(); bmp.Dispose();
    }
}
