// Stage 4C preview composer (System.Drawing). Builds FinalArt/Preview/Terrain_*_Preview.png and *_Stage4C_Gameplay.png
// from the HD terrain PNGs (FinalArt/Terrain), the placeholder PNGs (ArtReference/OriginalPNG) and HighResShot PIE
// captures (_Reports/shots). Tiling diagrams use the SAME formula as the BP construction scripts; collision boxes drawn
// on the PIE crops come from the level data (level_apply_4c_out.json values, hard-coded below).
using System;
using System.Collections.Generic;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Drawing.Imaging;
using System.Drawing.Text;
using System.IO;
using System.Text;

public static class Preview4C
{
    static Font F(float s, bool b = false) { return new Font("Microsoft JhengHei", s, b ? FontStyle.Bold : FontStyle.Regular, GraphicsUnit.Pixel); }
    static readonly Color BG = Color.FromArgb(18, 22, 44), PANEL = Color.FromArgb(30, 36, 66), INK = Color.FromArgb(235, 232, 220), DIM = Color.FromArgb(150, 156, 185),
        GOLD = Color.FromArgb(255, 214, 120), RED = Color.FromArgb(255, 110, 90), CYAN = Color.FromArgb(120, 220, 255);
    const float S = 0.5725f, CX = 572.5f, CY = 264f;   // HighResShot 1145x528, ortho width 2000
    static StringBuilder Log = new StringBuilder();
    static string Root, Tex, Old, Shots;

    static Graphics G(Bitmap b)
    {
        var g = Graphics.FromImage(b);
        g.InterpolationMode = InterpolationMode.HighQualityBicubic; g.SmoothingMode = SmoothingMode.AntiAlias;
        g.TextRenderingHint = TextRenderingHint.AntiAliasGridFit; g.PixelOffsetMode = PixelOffsetMode.Half; return g;
    }
    static Bitmap Canvas(int w, int h, string title, string sub, out Graphics g)
    {
        var bmp = new Bitmap(w, h, PixelFormat.Format32bppArgb); g = G(bmp); g.Clear(BG);
        Text(g, title, 24, 14, 26, INK, true); Text(g, sub, 26, 52, 15, DIM); return bmp;
    }
    static void Text(Graphics g, string s, float x, float y, float size = 14, Color? c = null, bool bold = false)
    { using (var b = new SolidBrush(c ?? INK)) g.DrawString(s, F(size, bold), b, x, y); }
    static void Checker(Graphics g, Rectangle r)
    {
        using (var br = new SolidBrush(PANEL)) g.FillRectangle(br, r);
        using (var hb = new HatchBrush(HatchStyle.LargeCheckerBoard, Color.FromArgb(40, 48, 84), PANEL)) g.FillRectangle(hb, r);
    }
    static Bitmap Load(string p) { using (var im = Image.FromFile(p)) return new Bitmap(im); }
    static Bitmap HD(string n) { return Load(Path.Combine(Tex, "T_LA_HD_" + n + ".png")); }
    static string Sh(string n) { return Path.Combine(Shots, n + ".png"); }

    // source piece shown 1:1 (or scaled) on checker, with caption
    static void Piece(Graphics g, Bitmap im, int x, int y, float k, string label, string note)
    {
        var r = new Rectangle(x, y, (int)(im.Width * k), (int)(im.Height * k));
        Checker(g, r);
        var old = g.InterpolationMode; g.InterpolationMode = InterpolationMode.NearestNeighbor;
        g.DrawImage(im, r, 0, 0, im.Width, im.Height, GraphicsUnit.Pixel); g.InterpolationMode = old;
        using (var p = new Pen(GOLD, 1.5f)) g.DrawRectangle(p, r);
        Text(g, label, x, r.Bottom + 4, 13, INK, true);
        if (note != null) Text(g, note, x, r.Bottom + 21, 12, DIM);
    }

    // ---- tiling plan (identical to the construction scripts) ----
    public class Plan { public float L, c, tw, unitLen; public int n; public bool half; public float scale; }
    static float RoundAway(float v) { return (float)Math.Round(v, MidpointRounding.AwayFromZero); }
    static Plan GroundPlan(float L)   // horizontal ground: TL 128, cap 64 when L >= 2*64 + 2*128
    {
        var p = new Plan { L = L }; float TL = 128, cw = 64;
        p.c = L >= 2 * cw + 2 * TL ? cw : 0; float inner = L - 2 * p.c;
        p.half = inner < TL * 0.75f; p.n = p.half ? 1 : Math.Max((int)RoundAway(inner / TL), 1);
        p.unitLen = p.half ? TL * 0.5f : TL; p.tw = inner / p.n; p.scale = p.tw / p.unitLen; return p;
    }
    static Plan PlatformPlan(float L)  // platform: TL 32, cap 16 when L >= 2*16 + 32
    {
        var p = new Plan { L = L }; float TL = 32, cw = 16;
        p.c = L >= 2 * cw + TL ? cw : 0; float inner = L - 2 * p.c;
        p.n = Math.Max((int)RoundAway(inner / TL), 1); p.unitLen = TL; p.tw = inner / p.n; p.scale = p.tw / TL; return p;
    }
    // draw a horizontal assembly at k px/UU; ticks under the strip mark piece boundaries (art itself left clean)
    static void Assembly(Graphics g, Plan p, Bitmap left, Bitmap mid, Bitmap right, float thickUU, int x, int y, float k, string label)
    {
        int h = (int)Math.Round(thickUU * k);
        var full = new Rectangle(x, y, (int)Math.Round(p.L * k), h);
        Checker(g, full);
        var old = g.InterpolationMode; g.InterpolationMode = InterpolationMode.HighQualityBicubic;
        var ticks = new List<float>();
        float cur = x;
        if (p.c > 0) { g.DrawImage(left, new RectangleF(cur, y, p.c * k, h), new RectangleF(0, 0, left.Width, left.Height), GraphicsUnit.Pixel); cur += p.c * k; ticks.Add(cur); }
        for (int i = 0; i < p.n; i++)
        {
            var src = p.half ? new RectangleF(0, 0, mid.Width / 2f, mid.Height) : new RectangleF(0, 0, mid.Width, mid.Height);
            g.DrawImage(mid, new RectangleF(cur, y, p.tw * k + 0.6f, h), src, GraphicsUnit.Pixel); cur += p.tw * k;
            if (i < p.n - 1) ticks.Add(cur);
        }
        if (p.c > 0) { ticks.Add(cur); g.DrawImage(right, new RectangleF(cur, y, p.c * k, h), new RectangleF(0, 0, right.Width, right.Height), GraphicsUnit.Pixel); }
        g.InterpolationMode = old;
        using (var pen = new Pen(CYAN, 1.5f) { DashStyle = DashStyle.Dash }) g.DrawRectangle(pen, full);   // = collision box
        using (var pen = new Pen(RED, 1.5f)) foreach (var t in ticks) g.DrawLine(pen, t, y + h + 2, t, y + h + 9);
        Text(g, label, x, y + h + 11, 13, INK);
    }

    // crop of a PIE capture; boxes = collision boxes (world, x0,z0,x1,z1) drawn as cyan dashed rectangles
    static void ShotCrop(Graphics g, string shot, float camx, float camz, float wx0, float wz0, float wx1, float wz1, Rectangle dst,
                         string label, string note, float[][] boxes)
    {
        float sx0 = CX + (wx0 - camx) * S, sx1 = CX + (wx1 - camx) * S, sy0 = CY - (wz1 - camz) * S, sy1 = CY - (wz0 - camz) * S;
        using (var im = Image.FromFile(shot)) g.DrawImage(im, dst, sx0, sy0, sx1 - sx0, sy1 - sy0, GraphicsUnit.Pixel);
        float kx = dst.Width / (wx1 - wx0), kz = dst.Height / (wz1 - wz0);
        g.SetClip(dst);
        if (boxes != null) foreach (var b in boxes)
                using (var p = new Pen(Color.FromArgb(235, CYAN), 1.6f) { DashStyle = DashStyle.Dash })
                    g.DrawRectangle(p, dst.X + (b[0] - wx0) * kx, dst.Y + (wz1 - b[3]) * kz, (b[2] - b[0]) * kx, (b[3] - b[1]) * kz);
        g.ResetClip();
        using (var p = new Pen(GOLD, 2)) g.DrawRectangle(p, dst);
        Text(g, label, dst.X, dst.Bottom + 6, 15, INK, true);
        if (note != null) Text(g, note, dst.X, dst.Bottom + 26, 13, DIM);
    }
    static float[] Box(float cx, float cz, float ex, float ez) { return new[] { cx - ex, cz - ez, cx + ex, cz + ez }; }
    static void Legend(Graphics g, int x, int y)
    {
        using (var p = new Pen(CYAN, 2) { DashStyle = DashStyle.Dash }) g.DrawLine(p, x, y + 9, x + 26, y + 9);
        Text(g, "碰撞盒（BoxComponent，未修改）", x + 32, y, 13, DIM);
        using (var p = new Pen(RED, 2)) g.DrawLine(p, x + 270, y + 3, x + 270, y + 15);
        Text(g, "拼接接縫位置", x + 280, y, 13, DIM);
    }
    // measure visible horizontal extent of the moving platform in a capture (row through its centre)
    static float[] MeasureRow(string shot, float camx, float camz, float wz, float wxa, float wxb)
    {
        using (var b = Load(shot))
        {
            int y = (int)Math.Round(CY - (wz - camz) * S);
            int xa = (int)(CX + (wxa - camx) * S), xb = (int)(CX + (wxb - camx) * S);
            var bg = b.GetPixel(xa, y - 30);
            int first = -1, last = -1;
            for (int x = xa; x <= xb; x++)
            {
                var c = b.GetPixel(x, y);
                int d = Math.Abs(c.R - bg.R) + Math.Abs(c.G - bg.G) + Math.Abs(c.B - bg.B);
                if (d > 60) { if (first < 0) first = x; last = x; }
            }
            if (first < 0) return null;
            return new[] { camx + (first - CX) / S, camx + (last + 1 - CX) / S };
        }
    }

    public static string Run(string root)
    {
        Root = root; Tex = Path.Combine(root, "FinalArt", "Terrain"); Old = Path.Combine(root, "ArtReference", "OriginalPNG");
        Shots = Path.Combine(root, "FinalArt", "_Reports", "shots");
        string outDir = Path.Combine(root, "FinalArt", "Preview");
        Bitmap top = HD("Ground_Top"), el = HD("Ground_EdgeL"), er = HD("Ground_EdgeR"), wall = HD("Wall_Tile"),
               pl = HD("Platform_L"), pm = HD("Platform_M"), pr = HD("Platform_R"), mp = HD("MovingPlatform");
        Bitmap oGround = Load(Path.Combine(Old, "T_LA_Ground.png")), oPlat = Load(Path.Combine(Old, "T_LA_Platform.png")), oMov = Load(Path.Combine(Old, "T_LA_MovingPlatform.png"));

        // ================= Ground =================
        {
            Graphics g; var bmp = Canvas(1400, 1330, "Terrain_Ground_Preview — 地面平鋪（BP_LA_Ground）",
                "Ground_Top 256×128 px（128×64 UU）水平重複 + EdgeL/EdgeR 64×64 UU 端蓋；數量由碰撞寬度計算，抵銷 Actor 縮放，餘數平均分配到每片（不拉伸單張）", out g);
            int y = 92;
            Text(g, "來源素材（PPUU 2，Center Center，無 Sprite 碰撞，三線性過濾）", 30, y, 16, GOLD, true); y += 28;
            Piece(g, el, 30, y, 1, "Ground_EdgeL", "128×128 px → 64×64 UU");
            Piece(g, top, 180, y, 1, "Ground_Top", "256×128 px → 128×64 UU（wrap 接縫差 0）");
            Piece(g, er, 460, y, 1, "Ground_EdgeR", "128×128 px → 64×64 UU");
            Piece(g, oGround, 640, y, 128f / Math.Max(oGround.Width, oGround.Height), "舊佔位 T_LA_Ground（保留未刪）", "僅在未設定 TileMiddle 時顯示");
            Text(g, "半片 S_LA_HD_Ground_TopHalf（Top 左 128 px = 64×64 UU）", 830, y + 10, 13, INK, true);
            Text(g, "只在內寬 < 96 UU 時單獨使用（Forest Pit_B_Deep），不與整片相鄰。", 830, y + 30, 12, DIM);
            y += 128 + 56;

            Text(g, "平鋪計算（與 Construction Script 相同公式；k = 0.85 px/UU，青色虛線 = 碰撞盒，紅色刻度 = 接縫）", 30, y, 16, GOLD, true); y += 30;
            var rows = new[] { Tuple.Create("Forest Ground_A", 1280f), Tuple.Create("Forest Ground_B", 1408f), Tuple.Create("Forest Ground_C", 1152f),
                               Tuple.Create("Forest Pit_A（坑底）", 268.8f), Tuple.Create("Forest Pit_B_Deep（深坑底）", 64f),
                               Tuple.Create("Village Ground_1", 1600f), Tuple.Create("Village Ground_2", 1024f), Tuple.Create("Village Ground_3", 1216f) };
            float k = 0.85f;
            foreach (var r in rows)
            {
                var p = GroundPlan(r.Item2);
                string lab = string.Format("{0}：碰撞寬 {1} UU → {2}{3} 片 × {4:0.##} UU（每片 X 縮放 ×{5:0.000}）{6}，視覺總寬 {7:0.##} UU，誤差 0",
                    r.Item1, r.Item2, p.half ? "半片 " : "", p.n, p.tw, p.scale, p.c > 0 ? " + 端蓋 2×64 UU（×1.000）" : "（太窄，不加端蓋）", p.c * 2 + p.tw * p.n);
                Assembly(g, p, el, top, er, 64, 30, y, k, lab);
                Log.AppendLine(lab);
                y += (int)(64 * k) + 34;
            }
            y += 6;
            Text(g, "PIE 實機（HighResShot）：可見地面頂與碰撞頂重合（實測 visual_top − box_top = 0.00 UU）", 30, y, 16, GOLD, true); y += 28;
            ShotCrop(g, Sh("v4c_moving_a"), 899.66f, 94f, 700, -70, 1800, 110, new Rectangle(30, y, 660, 108),
                "Village Ground_1 右端蓋 ／ Ground_2 左端蓋", "角色腳底在 Z=32 地面頂（腳底間隙 −1.34 UU，與 4A/4B 相同）",
                new[] { Box(200, 0, 800, 32), Box(2112, 0, 512, 32) });
            ShotCrop(g, Sh("f4c_pitfloor"), 700.02f, -65.88f, 420, -230, 1100, 70, new Rectangle(720, y, 400, 176),
                "Forest Pit_A 坑底也已套用地面", "2 片 × 134.4 UU（×1.05），無端蓋",
                new[] { Box(0, 0, 640, 32), Box(770, -160, 134.4f, 32), Box(1600, 0, 704, 32) });
            ShotCrop(g, Sh("f4c_gameplay2"), 1299.87f, 269.93f, 310, -50, 2290, 60, new Rectangle(30, y + 160, 660, 37),
                "Forest Ground_B 長段（10 片 + 2 端蓋 = 12 個實例）", null, new[] { Box(1600, 0, 704, 32) });
            Legend(g, 720, y + 236);
            bmp.Save(Path.Combine(outDir, "Terrain_Ground_Preview.png"), ImageFormat.Png); g.Dispose(); bmp.Dispose();
        }
        // ================= Wall =================
        {
            Graphics g; var bmp = Canvas(1240, 860, "Terrain_Wall_Preview — 牆面垂直平鋪（Wall_L / Wall_R）",
                "同一個 BP_LA_Ground，實例設定 bTileVertical = True → 改用 Wall_Tile 垂直重複；牆面不旋轉地面素材；尺寸 64×768 UU 與碰撞不變", out g);
            int y = 92;
            Piece(g, wall, 30, y, 1, "Wall_Tile", "128×256 px → 64×128 UU（垂直 wrap 接縫差 0）");
            // assembled wall: 768 / 128 = 6 tiles, k = 0.5 px/UU
            float k = 0.5f; int wx = 330, wy = y; int wW = (int)(64 * k * 2), tH = (int)(128 * k * 2) / 2;
            float kk = 0.55f; var wr = new Rectangle(wx, wy, (int)(64 * kk), (int)(768 * kk));
            Checker(g, wr);
            for (int i = 0; i < 6; i++)
                g.DrawImage(wall, new RectangleF(wx, wy + i * 128 * kk, 64 * kk, 128 * kk + 0.6f), new RectangleF(0, 0, wall.Width, wall.Height), GraphicsUnit.Pixel);
            using (var pen = new Pen(CYAN, 1.5f) { DashStyle = DashStyle.Dash }) g.DrawRectangle(pen, wr);
            using (var pen = new Pen(RED, 1.5f)) for (int i = 1; i < 6; i++) g.DrawLine(pen, wx + 64 * kk + 2, wy + i * 128 * kk, wx + 64 * kk + 9, wy + i * 128 * kk);
            Text(g, "右側組合 →  768 UU ÷ 128 = 6 片 × 128 UU", 30, y + 330, 13, INK, true);
            Text(g, "（每片 Z 縮放 ×1.000，X ×1.000；紅色刻度 = 接縫）", 30, y + 350, 12, DIM);
            Log.AppendLine("Wall_L/Wall_R: 768 UU -> 6 x 128 UU (x1.000) both levels");
            ShotCrop(g, Sh("v4c_gameplay"), -248.26f, 94.2f, -760, -60, -380, 550, new Rectangle(480, y, 330, 530),
                "Village Wall_L（PIE）", "6 片垂直接合，接縫不可見", new[] { Box(-632, 384, 32, 384), Box(200, 0, 800, 32) });
            ShotCrop(g, Sh("f4c_wall"), -559.59f, 94.74f, -800, -60, -420, 550, new Rectangle(850, y, 330, 530),
                "Forest Wall_L（PIE）", "角色停在牆面 22.1 UU 處（膠囊半徑 22）", new[] { Box(-672, 384, 32, 384), Box(0, 0, 640, 32) });
            Text(g, "碰撞測試（la_4c_checks.py walls，實際 Move 輸入推牆 1.5 s）：左牆面 X=−640 → 最小 X −617.9；右牆面 X=3776 → 最大 X 3753.9；無穿牆、無掉落。", 30, y + 600, 14);
            Text(g, "牆面碰撞盒 64×768 UU、BlockAll 不變；可見範圍＝碰撞盒（visual − box = 0.00 / 0.00 UU）。", 30, y + 624, 14);
            Legend(g, 30, y + 660);
            bmp.Save(Path.Combine(outDir, "Terrain_Wall_Preview.png"), ImageFormat.Png); g.Dispose(); bmp.Dispose();
        }
        // ================= Platform =================
        {
            Graphics g; var bmp = Canvas(1300, 1000, "Terrain_Platform_Preview — 三段式平台（BP_LA_Platform）",
                "Platform_L（16 UU）+ Platform_M（32 UU）× N + Platform_R（16 UU），高度 16 UU；N 由碰撞寬度計算；站立面 = 碰撞頂", out g);
            int y = 92;
            Piece(g, pl, 30, y, 3, "Platform_L", "32×32 px → 16×16 UU");
            Piece(g, pm, 185, y, 3, "Platform_M", "64×32 px → 32×16 UU");
            Piece(g, pr, 405, y, 3, "Platform_R", "32×32 px → 16×16 UU");
            Piece(g, oPlat, 540, y, 96f / Math.Max(oPlat.Width, oPlat.Height), "舊佔位 T_LA_Platform（保留）", null);
            Text(g, "（放大 3 倍顯示）端蓋外側 4 px（2 UU）為圓角；內部 alpha ≈ 253，視覺為不透明。", 740, y + 20, 13, DIM);
            Text(g, "Platform_M 左右 wrap 接縫差 0；端蓋與 M 接合差 0。", 740, y + 40, 13, DIM);
            y += 96 + 56;
            Text(g, "平鋪計算（k = 2 px/UU）", 30, y, 16, GOLD, true); y += 28;
            foreach (var r in new[] { Tuple.Create("64 UU（Forest Platform_3/4/6/7）", 64f), Tuple.Create("192 UU（Forest Platform_1/2，Village Platform_A–D）", 192f),
                                     Tuple.Create("256 UU（Forest Platform_5）", 256f) })
            {
                var p = PlatformPlan(r.Item2);
                string lab = string.Format("{0}：L + M × {1}（每片 {2:0.##} UU，×{3:0.000}）+ R，總寬 {4:0.##} UU，誤差 0", r.Item1, p.n, p.tw, p.scale, p.c * 2 + p.tw * p.n);
                Assembly(g, p, pl, pm, pr, 16, 30, y, 2f, lab); Log.AppendLine(lab);
                y += 32 + 40;
            }
            y += 4;
            Text(g, "PIE 實機：腳底與平台頂對齊；平台位置與跳躍路線未改（14 段可達性測試全數通過）", 30, y, 16, GOLD, true); y += 28;
            ShotCrop(g, Sh("v4c_platforms"), 2399.63f, 399.93f, 1920, 150, 3060, 430, new Rectangle(30, y, 740, 182),
                "Village Platform_A / B / C（192 UU）", "角色站在 Platform_B（頂 Z=338）",
                new[] { Box(2050, 180, 96, 8), Box(2400, 330, 96, 8), Box(2900, 240, 96, 8) });
            ShotCrop(g, Sh("f4c_gameplay"), 1599.53f, 449.92f, 1540, 350, 2110, 610, new Rectangle(800, y, 450, 205),
                "Forest Platform_4（64）／ Platform_5（256）", "角色站在 Platform_4（頂 Z=388）",
                new[] { Box(1600, 380, 32, 8), Box(1950, 560, 128, 8) });
            ShotCrop(g, Sh("f4c_gameplay2"), 1299.87f, 269.93f, 380, 160, 1380, 360, new Rectangle(30, y + 250, 740, 148),
                "Forest Platform_1 / 2 / 3", "192 UU = L + 5M + R；64 UU = L + 1M + R",
                new[] { Box(500, 200, 96, 8), Box(770, 320, 96, 8), Box(1300, 200, 32, 8) });
            Legend(g, 800, y + 270);
            bmp.Save(Path.Combine(outDir, "Terrain_Platform_Preview.png"), ImageFormat.Png); g.Dispose(); bmp.Dispose();
        }
        // ================= Moving platform =================
        {
            Graphics g; var bmp = Canvas(1300, 590, "Terrain_MovingPlatform_Preview — 移動平台（BP_LA_MovingPlatform）",
                "新增 HDVisual（PaperSprite，掛在 Collision 下，NoCollision）顯示 MovingPlatform 384×32 px = 192×16 UU；移動邏輯（EventGraph）完全未改", out g);
            int y = 92;
            Piece(g, mp, 30, y, 1.5f, "MovingPlatform", "384×32 px → 192×16 UU（放大 1.5 倍）");
            Piece(g, oMov, 680, y, 1.5f * 384f / Math.Max(oMov.Width, 1) * 0.5f, "舊佔位 T_LA_MovingPlatform（保留，隱藏）", null);
            y += 48 + 60;
            var A = MeasureRow(Sh("v4c_moving_a"), 899.66f, 94f, 24, 1010, 1590);
            var B = MeasureRow(Sh("v4c_moving_b"), 899.71f, 94f, 24, 1010, 1590);
            string ma = A == null ? "（未偵測到）" : string.Format("可見 X {0:0} ~ {1:0}，寬 ≈ {2:0} UU", A[0], A[1], A[1] - A[0]);
            string mb = B == null ? "（未偵測到）" : string.Format("可見 X {0:0} ~ {1:0}，寬 ≈ {2:0} UU", B[0], B[1], B[1] - B[0]);
            Log.AppendLine("moving A: " + ma + " | B: " + mb);
            ShotCrop(g, Sh("v4c_moving_a"), 899.66f, 94f, 960, -40, 1640, 80, new Rectangle(30, y, 600, 106),
                "PIE 時刻 A", ma + "（兩端各 1.5 UU 圓角透明 → 192 − 3）", new[] { Box(200, 0, 800, 32), Box(2112, 0, 512, 32) });
            ShotCrop(g, Sh("v4c_moving_b"), 899.71f, 94f, 960, -40, 1640, 80, new Rectangle(660, y, 600, 106),
                "PIE 時刻 B（另一次截圖，不同相位）", mb, new[] { Box(200, 0, 800, 32), Box(2112, 0, 512, 32) });
            y += 106 + 64;
            Text(g, "同步測試（la_4c_checks.py moving，PIE 中每幀取樣 6 秒，353 個樣本）", 30, y, 16, GOLD, true); y += 30;
            var lines = new[] {
                "• HDVisual 世界座標 − 碰撞盒世界座標：X 最大差 0.0000、Z 最大差 0.0000 UU（視覺跟隨平台，無延遲）",
                "• 碰撞盒移動範圍 X 1096.0 ~ 1504.0（= 1300 ± MoveDistance 204），MovePeriod 4.0 s，與原設定相同",
                "• HDVisual 世界縮放 1.000 × 1.000 → 顯示 192×16 UU（碰撞盒 extent 96×8，Actor 縮放 3 已被抵銷）",
                "• 編輯器量測：visual − box extent = 0.00 / 0.00，visual top − box top = 0.00 UU",
                "• la_stage3_run.py 連續遊玩：board moving platform → ride platform 成功，0 死亡，14.24 s 通關（60 s 限時）" };
            foreach (var s in lines) { Text(g, s, 30, y, 14); y += 24; }
            Legend(g, 30, y + 10);
            bmp.Save(Path.Combine(outDir, "Terrain_MovingPlatform_Preview.png"), ImageFormat.Png); g.Dispose(); bmp.Dispose();
        }
        Gameplay(Path.Combine(outDir, "Forest_Stage4C_Gameplay.png"), "Forest_Stage4C_Gameplay — 沉睡森林（第四階段 C）",
            Sh("f4c_gameplay2"), "PIE：地面（端蓋 + Ground_Top 平鋪）、坑底、三段式平台（64 / 192 / 256 UU）；4A 角色、4B 道具保持不變",
            Sh("f4c_pitfloor"), "PIE：角色站在 Pit_A 坑底（坑底同樣套用地面素材），兩側地面端蓋，上方平台與火種");
        Gameplay(Path.Combine(outDir, "Village_Stage4C_Gameplay.png"), "Village_Stage4C_Gameplay — 失光村莊（第四階段 C）",
            Sh("v4c_moving_a"), "PIE：Ground_1 / Ground_2 端蓋與 HD 移動平台；房屋（House_1/2，VisualSprite）與背景未更換",
            Sh("v4c_platforms"), "PIE：角色站在 Platform_B；Platform_A–D（192 UU，L + 5M + R），下方 Ground_2 與尖刺");
        File.WriteAllText(Path.Combine(root, "FinalArt", "_Reports", "preview4c_measure.txt"), Log.ToString(), new UTF8Encoding(false));
        return Log.ToString();
    }
    static void Gameplay(string outPath, string title, string a, string capA, string b, string capB)
    {
        Graphics g; var bmp = Canvas(1145 + 60, 96 + 2 * (528 + 50) + 40, title, "PIE 實機畫面（HighResShot 1145×528，僅含 3D 場景；HUD 為 UMG 疊加層，不在此截圖內）", out g);
        int y = 96;
        foreach (var t in new[] { Tuple.Create(a, capA), Tuple.Create(b, capB) })
        {
            using (var im = Image.FromFile(t.Item1)) g.DrawImage(im, new Rectangle(30, y, 1145, 528));
            using (var p = new Pen(GOLD, 2)) g.DrawRectangle(p, 30, y, 1145, 528);
            Text(g, t.Item2, 30, y + 534, 15);
            y += 528 + 50;
        }
        bmp.Save(outPath, ImageFormat.Png); g.Dispose(); bmp.Dispose();
    }
}
