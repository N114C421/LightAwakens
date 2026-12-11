// Stage 4B preview composer (System.Drawing). Builds the 7 FinalArt/Preview/Props_*/…_Stage4B_* images from
// the HD source PNGs, the placeholder PNGs (ArtReference/OriginalPNG) and HighResShot PIE captures (_Reports/shots).
// Also measures alpha bounds / pole columns of the source images and converts them to world units.
using System;
using System.Collections.Generic;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Drawing.Imaging;
using System.Drawing.Text;
using System.IO;
using System.Text;

public static class Preview4B
{
    static Font F(float s, bool b = false) { return new Font("Microsoft JhengHei", s, b ? FontStyle.Bold : FontStyle.Regular, GraphicsUnit.Pixel); }
    static readonly Color BG = Color.FromArgb(18, 22, 44), PANEL = Color.FromArgb(30, 36, 66), INK = Color.FromArgb(235, 232, 220), DIM = Color.FromArgb(150, 156, 185),
        GOLD = Color.FromArgb(255, 214, 120), RED = Color.FromArgb(255, 110, 90), CYAN = Color.FromArgb(120, 200, 255), KILL = Color.FromArgb(255, 70, 70);
    const float S = 0.5725f;          // px per UU in the 1145x528 HighResShot capture (ortho width 2000)
    const float CX = 572.5f, CY = 264f;
    static StringBuilder Log = new StringBuilder();

    static Graphics G(Bitmap b, bool nearest = false)
    {
        var g = Graphics.FromImage(b);
        g.InterpolationMode = nearest ? InterpolationMode.NearestNeighbor : InterpolationMode.HighQualityBicubic;
        g.SmoothingMode = SmoothingMode.AntiAlias; g.TextRenderingHint = TextRenderingHint.AntiAliasGridFit; g.PixelOffsetMode = PixelOffsetMode.Half;
        return g;
    }
    static Bitmap Canvas(int w, int h, string title, string sub, out Graphics g)
    {
        var bmp = new Bitmap(w, h, PixelFormat.Format32bppArgb); g = G(bmp); g.Clear(BG);
        using (var b = new SolidBrush(INK)) g.DrawString(title, F(26, true), b, 24, 14);
        using (var b = new SolidBrush(DIM)) g.DrawString(sub, F(15), b, 26, 52);
        return bmp;
    }
    static void Text(Graphics g, string s, float x, float y, float size = 14, Color? c = null, bool bold = false)
    { using (var b = new SolidBrush(c ?? INK)) g.DrawString(s, F(size, bold), b, x, y); }
    static void Checker(Graphics g, Rectangle r)
    {
        using (var br = new SolidBrush(PANEL)) g.FillRectangle(br, r);
        using (var hb = new HatchBrush(HatchStyle.LargeCheckerBoard, Color.FromArgb(40, 48, 84), PANEL)) g.FillRectangle(hb, r);
    }
    static Bitmap Load(string p) { using (var im = Image.FromFile(p)) return new Bitmap(im); }

    // ---- measurements on source images ----
    static Rectangle ABox(Bitmap b, int th = 24)
    {
        int x0 = b.Width, y0 = b.Height, x1 = -1, y1 = -1;
        for (int y = 0; y < b.Height; y++) for (int x = 0; x < b.Width; x++)
                if (b.GetPixel(x, y).A > th) { if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y; }
        return x1 < 0 ? Rectangle.Empty : Rectangle.FromLTRB(x0, y0, x1 + 1, y1 + 1);
    }
    // centre of the opaque run in the bottom 'frac' of the image (pole / post foot), averaged over rows
    static float FootCenter(Bitmap b, float frac, int th = 24)
    {
        var bx = ABox(b, th); double sum = 0; int n = 0;
        for (int y = (int)(bx.Bottom - bx.Height * frac); y < bx.Bottom; y++)
        {
            int a = -1, z = -1;
            for (int x = 0; x < b.Width; x++) if (b.GetPixel(x, y).A > th) { if (a < 0) a = x; z = x; }
            if (a >= 0) { sum += (a + z + 1) / 2.0; n++; }
        }
        return n > 0 ? (float)(sum / n) : b.Width / 2f;
    }
    static string Uu(float v) { return v.ToString("0.00"); }

    // draw a sprite into dst (same world size for both images) with foot line + foot centre line
    static void SpritePanel(Graphics g, Bitmap im, Rectangle dst, bool nearest, string label, string note, float footY, float footX)
    {
        Checker(g, dst);
        var old = g.InterpolationMode; g.InterpolationMode = nearest ? InterpolationMode.NearestNeighbor : InterpolationMode.HighQualityBicubic;
        g.DrawImage(im, dst, 0, 0, im.Width, im.Height, GraphicsUnit.Pixel); g.InterpolationMode = old;
        float sy = dst.Height / (float)im.Height, sx = dst.Width / (float)im.Width;
        using (var p = new Pen(Color.FromArgb(220, RED), 1.5f)) g.DrawLine(p, dst.X - 8, dst.Y + footY * sy, dst.Right + 8, dst.Y + footY * sy);
        using (var p = new Pen(Color.FromArgb(200, CYAN), 1.5f) { DashStyle = DashStyle.Dash }) g.DrawLine(p, dst.X + footX * sx, dst.Y, dst.X + footX * sx, dst.Bottom);
        using (var p = new Pen(GOLD, 2)) g.DrawRectangle(p, dst);
        Text(g, label, dst.X, dst.Bottom + 6, 15, INK, true);
        if (note != null) using (var b = new SolidBrush(DIM)) g.DrawString(note, F(13), b, new RectangleF(dst.X, dst.Bottom + 26, Math.Max(dst.Width + 60, 200), 40));
    }
    // crop of a PIE capture (screen rect from world rect), zoomed into dst, with world guide lines
    static void ShotCrop(Graphics g, string shot, float camx, float camz, float wx0, float wz1, float wx1, float wz0, Rectangle dst, string label, string note,
                         float[] hLinesZ, float[] vLinesX, RectangleF[] killBoxes = null, bool nearest = false)
    {
        float sx0 = CX + (wx0 - camx) * S, sx1 = CX + (wx1 - camx) * S, sy0 = CY - (wz1 - camz) * S, sy1 = CY - (wz0 - camz) * S;
        var src = RectangleF.FromLTRB(sx0, sy0, sx1, sy1);
        using (var im = Image.FromFile(shot))
        {
            var old = g.InterpolationMode; g.InterpolationMode = nearest ? InterpolationMode.NearestNeighbor : InterpolationMode.HighQualityBicubic;
            g.DrawImage(im, dst, src.X, src.Y, src.Width, src.Height, GraphicsUnit.Pixel); g.InterpolationMode = old;
        }
        float kx = dst.Width / (wx1 - wx0), kz = dst.Height / (wz1 - wz0);
        Func<float, float> X = x => dst.X + (x - wx0) * kx; Func<float, float> Y = z => dst.Y + (wz1 - z) * kz;
        if (hLinesZ != null) foreach (var z in hLinesZ) using (var p = new Pen(Color.FromArgb(200, RED), 1.5f)) g.DrawLine(p, dst.X, Y(z), dst.Right, Y(z));
        if (vLinesX != null) foreach (var x in vLinesX) using (var p = new Pen(Color.FromArgb(190, CYAN), 1.5f) { DashStyle = DashStyle.Dash }) g.DrawLine(p, X(x), dst.Y, X(x), dst.Bottom);
        if (killBoxes != null) foreach (var k in killBoxes)
                using (var p = new Pen(Color.FromArgb(230, KILL), 2) { DashStyle = DashStyle.Dot }) g.DrawRectangle(p, X(k.Left), Y(k.Bottom), (k.Width) * kx, (k.Height) * kz);
        using (var p = new Pen(GOLD, 2)) g.DrawRectangle(p, dst);
        Text(g, label, dst.X, dst.Bottom + 6, 15, INK, true);
        if (note != null) Text(g, note, dst.X, dst.Bottom + 26, 13, DIM);
    }
    static void LegendLines(Graphics g, int x, int y, string red, string cyan, string kill = null)
    {
        using (var p = new Pen(RED, 2)) g.DrawLine(p, x, y + 9, x + 26, y + 9); Text(g, red, x + 32, y, 13, DIM);
        int x2 = x + 40 + (int)g.MeasureString(red, F(13)).Width;
        using (var p = new Pen(CYAN, 2) { DashStyle = DashStyle.Dash }) g.DrawLine(p, x2, y + 9, x2 + 26, y + 9); Text(g, cyan, x2 + 32, y, 13, DIM);
        if (kill != null)
        {
            int x3 = x2 + 40 + (int)g.MeasureString(cyan, F(13)).Width;
            using (var p = new Pen(KILL, 2) { DashStyle = DashStyle.Dot }) g.DrawLine(p, x3, y + 9, x3 + 26, y + 9); Text(g, kill, x3 + 32, y, 13, DIM);
        }
    }

    // world-space foot / foot-centre of a sprite placed at (cx,cz) with ppuu & scale
    static void World(Bitmap b, float ppuu, float scale, float frac, out float bottomOffUU, out float footXOffUU, out Rectangle box, out float footPx)
    {
        box = ABox(b); footPx = FootCenter(b, frac);
        bottomOffUU = (box.Bottom - b.Height / 2f) / ppuu * scale;  // below centre
        footXOffUU = (footPx - b.Width / 2f) / ppuu * scale;
    }

    // ---------- two-state prop comparison ----------
    static void TwoState(string outPath, string title, string sub, string phA, string phB, string hdA, string hdB, string[] names,
                         float phPpuu, float hdPpuu, float scale, float frac, int panelW, int panelH,
                         string shotA, string shotB, float camA, float camB, float camZ, float propX, float propZ, float groundZ, float cropHalfW, float cropTop, float cropBot)
    {
        Bitmap pA = Load(phA), pB = Load(phB), hA = Load(hdA), hB = Load(hdB);
        float bA, fA, bB, fB, qA, qB, rA, rB; Rectangle boxA, boxB, xa, xb; float fpA, fpB, fpa, fpb;
        World(hA, hdPpuu, scale, frac, out bA, out fA, out boxA, out fpA);
        World(hB, hdPpuu, scale, frac, out bB, out fB, out boxB, out fpB);
        World(pA, phPpuu, scale, frac, out qA, out rA, out xa, out fpa);
        World(pB, phPpuu, scale, frac, out qB, out rB, out xb, out fpb);
        float gapA = (propZ - bA) - groundZ, gapB = (propZ - bB) - groundZ;
        string m = string.Format("{0}: HD {1} 底部 = 中心下 {2} UU（距地面 {3} UU）、腳/桿中心 X 偏移 {4} UU ｜ HD {5} 底部 = 中心下 {6} UU（距地面 {7} UU）、X 偏移 {8} UU ｜ 兩狀態差：底部 {9} UU、X {10} UU",
            title, names[0], Uu(bA), Uu(gapA), Uu(fA), names[1], Uu(bB), Uu(gapB), Uu(fB), Uu(Math.Abs(bA - bB)), Uu(Math.Abs(fA - fB)));
        Log.AppendLine(m);
        Log.AppendLine(string.Format("   placeholder: {0} 底部 {1} UU / X {2} UU ; {3} 底部 {4} UU / X {5} UU", names[0], Uu(qA), Uu(rA), names[1], Uu(qB), Uu(rB)));

        float cw = cropHalfW * 2, chh = cropTop + cropBot; int dw = 560, dh = (int)(dw * chh / cw);
        if (dh > 440) { dh = 440; dw = (int)(dh * cw / chh); }
        int gap = 70, W = Math.Max(1240, 60 + 4 * panelW + 3 * gap), top = 100, H = top + 8 + panelH + 90 + dh + 200;
        Graphics g; var bmp = Canvas(W, H, title, "", out g);
        using (var b = new SolidBrush(DIM)) g.DrawString(sub, F(15), b, new RectangleF(26, 52, W - 50, 44));
        int x = 30;
        Text(g, "素材比較（同世界尺寸：佔位圖 PPUU " + phPpuu + "、HD PPUU " + hdPpuu + "，Actor 縮放 " + scale + "）", x, top - 8, 14, GOLD, true);
        SpritePanel(g, pA, new Rectangle(x, top + 16, panelW, panelH), true, "佔位圖 " + names[0], pA.Width + "×" + pA.Height + " px", xa.Bottom, fpa); x += panelW + gap;
        SpritePanel(g, pB, new Rectangle(x, top + 16, panelW, panelH), true, "佔位圖 " + names[1], pB.Width + "×" + pB.Height + " px", xb.Bottom, fpb); x += panelW + gap;
        SpritePanel(g, hA, new Rectangle(x, top + 16, panelW, panelH), false, "HD " + names[0], hA.Width + "×" + hA.Height + " px\n底 y=" + boxA.Bottom + "、腳中心 x=" + fpA.ToString("0.0"), boxA.Bottom, fpA); x += panelW + gap;
        SpritePanel(g, hB, new Rectangle(x, top + 16, panelW, panelH), false, "HD " + names[1], hB.Width + "×" + hB.Height + " px\n底 y=" + boxB.Bottom + "、腳中心 x=" + fpB.ToString("0.0"), boxB.Bottom, fpB);

        int y2 = top + 16 + panelH + 90;
        Text(g, "遊戲內實際畫面（PIE，HighResShot，同一攝影機位置；狀態由實際操作切換）", 30, y2 - 24, 14, GOLD, true);
        ShotCrop(g, shotA, camA, camZ, propX - cropHalfW, propZ + cropTop, propX + cropHalfW, propZ - cropBot, new Rectangle(30, y2, dw, dh), "遊戲內 " + names[0], null,
                 new[] { groundZ }, new[] { propX + fA });
        ShotCrop(g, shotB, camB, camZ, propX - cropHalfW, propZ + cropTop, propX + cropHalfW, propZ - cropBot, new Rectangle(30 + dw + 30, y2, dw, dh), "遊戲內 " + names[1], null,
                 new[] { groundZ }, new[] { propX + fB });
        int ty = y2 + dh + 52;
        LegendLines(g, 30, ty, "素材：不透明像素底部 ／ 遊戲內：地面 Z=" + groundZ, "腳／桿中心");
        using (var b = new SolidBrush(INK))
            g.DrawString(string.Format("量測（世界單位）：{0} 底部距地面 {1} UU、{2} 底部距地面 {3} UU（與佔位圖相同，約 1 螢幕像素嵌入地面）；兩狀態底部差 {4} UU、腳／桿中心水平差 {5} UU（1 UU ≈ 0.57 螢幕像素）。",
                names[0], Uu(gapA), names[1], Uu(gapB), Uu(Math.Abs(bA - bB)), Uu(Math.Abs(fA - fB))), F(14), b, new RectangleF(30, ty + 26, W - 60, 44));
        using (var b = new SolidBrush(DIM))
            g.DrawString("Sprite 元件位置、縮放於兩狀態下相同（PIE 讀值），狀態切換只換 Sprite 圖片。", F(14), b, new RectangleF(30, ty + 74, W - 60, 24));
        bmp.Save(outPath, ImageFormat.Png); g.Dispose(); bmp.Dispose();
    }

    public static string Run(string root)
    {
        string props = Path.Combine(root, "FinalArt", "Props"), ph = Path.Combine(root, "ArtReference", "OriginalPNG"),
               shots = Path.Combine(root, "FinalArt", "_Reports", "shots"), outDir = Path.Combine(root, "FinalArt", "Preview");
        Func<string, string> P = n => Path.Combine(props, n); Func<string, string> Q = n => Path.Combine(ph, n); Func<string, string> Sh = n => Path.Combine(shots, n + ".png");
        Graphics g; Bitmap bmp;

        // ---------------- FireSeed ----------------
        {
            var hd = Load(P("T_LA_HD_FireSeed.png")); var pl = Load(Q("T_LA_FireSeed.png")); var bx = ABox(hd);
            Log.AppendLine(string.Format("FireSeed: HD {0}x{1}, alpha bbox {2},{3} {4}x{5} => 世界 {6}x{7} UU (scale 3)", hd.Width, hd.Height, bx.X, bx.Y, bx.Width, bx.Height,
                Uu(bx.Width / 6f * 3), Uu(bx.Height / 6f * 3)));
            bmp = Canvas(1240, 640, "Props_FireSeed_Preview — 火種 FireSeed",
                "T_LA_HD_FireSeed 96×96、PPUU 6、Center Center、無 Sprite 碰撞；基礎尺寸 16×16 UU（同佔位圖），Actor 元件縮放 3 → 48×48 UU", out g);
            int y = 110;
            SpritePanel(g, pl, new Rectangle(30, y, 240, 240), true, "佔位圖 T_LA_FireSeed", pl.Width + "×" + pl.Height + " px（PPUU 1）", ABox(pl).Bottom, pl.Width / 2f);
            SpritePanel(g, hd, new Rectangle(300, y, 240, 240), false, "HD T_LA_HD_FireSeed", "96×96 px（PPUU 6）\n不透明 " + bx.Width + "×" + bx.Height + " px", bx.Bottom, hd.Width / 2f);
            // in-game: forest_lantern_off cam (79.89,94): FireSeed_2 (770,380) and FireSeed_3 (820,-80, pit floor)
            ShotCrop(g, Sh("forest_lantern_off"), 79.89f, 94f, 722, 428, 818, 332, new Rectangle(570, y, 240, 240), "遊戲內 FireSeed_2（放大 ×4.4）", "排序優先度 2、Y=-10", null, null, null, true);
            ShotCrop(g, Sh("forest_lantern_off"), 79.89f, 94f, 380, 470, 1060, -160, new Rectangle(840, y, 370, 342), "遊戲內原尺寸範圍（1:1.3）", "森林前段三顆火種（平台上 2 顆、坑底 1 顆）", null, null);
            Text(g, "辨識度：Sprite 48×48 UU，不透明火焰 28×42 UU → 螢幕約 16×24 px；橘黃火焰在深藍背景下清楚可辨（與佔位圖同尺寸），未另加光暈或任何元件。", 30, 520, 15);
            Text(g, "收集測試：la_stage2_test 08–11、27（計數 +1、不重複計算、收集後銷毀、HUD 同步）與 la_4b_props 實際觸碰收集皆通過。", 30, 548, 15);
            Text(g, "圖片來源：素材 PNG（FinalArt/Props、ArtReference/OriginalPNG）＋ PIE HighResShot（FinalArt/_Reports/shots/forest_lantern_off.png）。", 30, 576, 13, DIM);
            bmp.Save(Path.Combine(outDir, "Props_FireSeed_Preview.png"), ImageFormat.Png); g.Dispose(); bmp.Dispose();
        }
        // ---------------- Lantern ----------------
        TwoState(Path.Combine(outDir, "Props_Lantern_Comparison.png"), "Props_Lantern_Comparison — 路燈 Off / On",
            "192×384、PPUU 6、基礎 32×64 UU（同佔位圖）、元件縮放 3；Glow 512×512 PPUU 8（64 UU）縮放 6，位於 Y=-30、優先度 -1（角色 Y=0、優先度 10）",
            Q("T_LA_Lantern_Off.png"), Q("T_LA_Lantern_On.png"), P("T_LA_HD_Lantern_Off.png"), P("T_LA_HD_Lantern_On.png"), new[] { "Off", "On" },
            1, 6, 3, 0.12f, 160, 320, Sh("forest_lantern_off"), Sh("forest_lantern_on"), 79.89f, 80f, 94f, 150, 128, 34, 220, 270, 120);
        // ---------------- Checkpoint ----------------
        TwoState(Path.Combine(outDir, "Props_Checkpoint_Comparison.png"), "Props_Checkpoint_Comparison — Checkpoint 未啟用 / 已啟用",
            "192×384、PPUU 6、基礎 32×64 UU（同佔位圖）、元件縮放 3、Y=-20、優先度 0；啟用由角色實際進入觸發區切換",
            Q("T_LA_Checkpoint_Off.png"), Q("T_LA_Checkpoint_On.png"), P("T_LA_HD_Checkpoint_Off.png"), P("T_LA_HD_Checkpoint_On.png"), new[] { "Off", "On" },
            1, 6, 3, 0.12f, 160, 320, Sh("forest_cp_off"), Sh("forest_cp_on"), 2289.5f, 2290f, 94f, 2150, 128, 34, 200, 150, 130);
        // ---------------- Forest gate ----------------
        TwoState(Path.Combine(outDir, "Props_ForestGate_Comparison.png"), "Props_ForestGate_Comparison — 森林出口 Closed / Open",
            "256×384、PPUU 4、基礎 64×96 UU（同佔位圖 T_LA_Goal_*）、元件縮放 2、Y=-20、優先度 0；開門由實際完成任務觸發（村莊燈塔未更換）",
            Q("T_LA_Goal_Closed.png"), Q("T_LA_Goal_Open.png"), P("T_LA_HD_ForestGate_Closed.png"), P("T_LA_HD_ForestGate_Open.png"), new[] { "Closed", "Open" },
            1, 4, 2, 0.08f, 214, 320, Sh("forest_gate_closed"), Sh("forest_gate_open"), 3449.71f, 3450f, 94f, 3640, 128, 34, 220, 150, 130);

        // ---------------- Spikes ----------------
        {
            var tile = Load(P("T_LA_HD_Spikes_Tile.png")); var unitBox = ABox(tile);
            bmp = Canvas(1300, 980, "Props_Spikes_Preview — 尖刺平鋪（依 DeathZone 寬度）",
                "T_LA_HD_Spikes_Tile 128×64、PPUU 2；平鋪單元 S_LA_HD_Spikes_Unit = 左 32×64 px（16×32 UU），由 SpikesTiled（PaperGroupedSprite）依 KillBox 寬度重複", out g);
            int y = 108;
            var uni = tile.Clone(new Rectangle(0, 0, 32, 64), tile.PixelFormat);
            SpritePanel(g, tile, new Rectangle(30, y, 256, 128), false, "HD 原圖 Spikes_Tile", "128×64 px，不透明 y " + unitBox.Top + "–" + unitBox.Bottom, unitBox.Bottom, 64);
            SpritePanel(g, uni, new Rectangle(320, y, 64, 128), false, "平鋪單元", "32×64 px", unitBox.Bottom, 16);
            var plsp = Load(Q("T_LA_Spikes.png"));
            SpritePanel(g, plsp, new Rectangle(420, y, 256, 128), true, "佔位圖 T_LA_Spikes（已隱藏保留）", plsp.Width + "×" + plsp.Height + " px，舊做法為整張拉伸", ABox(plsp).Bottom, plsp.Width / 2f);

            int y2 = y + 128 + 80;
            Text(g, "遊戲內（PIE HighResShot）＋ KillBox 範圍（紅點線，依 Actor 位置 × 縮放計算）", 30, y2 - 24, 14, GOLD, true);
            // Forest DeathZone_Spikes (1580,48) sx 2 -> W 128, killbox z 32..64 ; cam forest_cp_off (2289.5,94)
            ShotCrop(g, Sh("forest_cp_off"), 2289.5f, 94f, 1490, 96, 1670, 16, new Rectangle(30, y2, 540, 240), "森林 DeathZone_Spikes：寬 128 UU → 8 片（每片 16 UU，縮放 1.00）", null,
                     new[] { 34f }, null, new[] { RectangleF.FromLTRB(1516, 32, 1644, 64) }, true);
            // Forest PitB (2464,-250) sx 5 -> W 320, z -266..-234
            ShotCrop(g, Sh("forest_cp_off"), 2289.5f, 94f, 2280, -200, 2648, -300, new Rectangle(620, y2, 640, 174), "森林 DeathZone_PitB：寬 320 UU → 20 片（每片 16 UU）", null,
                     null, null, new[] { RectangleF.FromLTRB(2304, -266, 2624, -234) }, true);
            int y3 = y2 + 300;
            // Village Spikes2 (4000,48) sx 1.5 -> W 96 ; capture test_single, cam = pawn (4313.2,94.2) (camera not logged for this first test shot)
            ShotCrop(g, Sh("test_single"), 4313.2f, 94.2f, 3930, 96, 4070, 16, new Rectangle(30, y3, 420, 240), "村莊 DeathZone_Spikes2：寬 96 UU → 6 片", "（此張攝影機位置以角色位置代入）",
                     new[] { 34f }, null, new[] { RectangleF.FromLTRB(3952, 32, 4048, 64) }, true);
            int tx = 500, ty = y3;
            Text(g, "全部 DeathZone 平鋪結果（編輯器內 la_4b_level_apply 讀值；PIE 中 probe 實例數一致）", tx, ty, 14, GOLD, true);
            string[] rows = {
                "關卡 / Actor              縮放X   KillBox 寬    片數   每片寬     單片 X 縮放",
                "森林 Spikes                2.0     128.0 UU      8     16.00 UU   1.000",
                "森林 PitB                  5.0     320.0 UU     20     16.00 UU   1.000",
                "村莊 Pit1                  9.4     601.6 UU     38     15.83 UU   0.990",
                "村莊 Spikes1              10.0     640.0 UU     40     16.00 UU   1.000",
                "村莊 Pit2                 13.7     876.8 UU     55     15.94 UU   0.996",
                "村莊 Spikes2               1.5      96.0 UU      6     16.00 UU   1.000" };
            for (int i = 0; i < rows.Length; i++) using (var f = new Font("Consolas", 13, i == 0 ? FontStyle.Bold : FontStyle.Regular, GraphicsUnit.Pixel)) using (var b = new SolidBrush(i == 0 ? GOLD : INK)) g.DrawString(rows[i], f, b, tx, ty + 28 + i * 22);
            Text(g, "• 可見尖刺寬度 = KillBox 寬度（每個 DeathZone 誤差 0）；單片 X 縮放 0.990–1.000，無明顯拉伸。", tx, ty + 28 + 7 * 22 + 12, 14);
            Text(g, "• 尖刺高度 13.75 UU（可見範圍 Z -8.6 ~ +5.1，相對 Actor），位於 KillBox ±16 UU 內；未更動碰撞。", tx, ty + 28 + 7 * 22 + 36, 14);
            Text(g, "• 死亡測試：la_stage2_reach R10（地面尖刺）、R11（深坑）、la_stage2_test 20/24、村莊 V09/V14 皆通過。", tx, ty + 28 + 7 * 22 + 60, 14);
            LegendLines(g, 30, y3 + 300, "地面頂 Z=34", "", "KillBox（死亡判定範圍）");
            bmp.Save(Path.Combine(outDir, "Props_Spikes_Preview.png"), ImageFormat.Png); g.Dispose(); bmp.Dispose();
        }
        // ---------------- Gameplay sheets ----------------
        Gameplay(Path.Combine(outDir, "Forest_Stage4B_Gameplay.png"), "Forest_Stage4B_Gameplay — 沉睡森林（第四階段 B）",
            Sh("forest_gameplay"), "實際遊玩中：已點亮 Lantern_2（光暈在角色後方）、地面尖刺（8 片平鋪）、已啟用 Checkpoint",
            Sh("forest_complete"), "實際完成任務後進入出口：出口 Open + 完成光暈（CompleteGlow，Y=0 優先度 -1）在角色與門之後");
        Gameplay(Path.Combine(outDir, "Village_Stage4B_Gameplay.png"), "Village_Stage4B_Gameplay — 失光村莊（第四階段 B）",
            Sh("village_gameplay"), "實際以 Interact 點亮 Lantern_1：路燈底部與屋頂對齊、光暈在角色後方（村莊房屋／背景未更換）",
            Sh("test_single"), "通關後：燈塔維持原圖 S_LA_Lighthouse_Lit；其完成光暈改用 HD Glow（CDO 繼承），角色左方地面尖刺 Spikes2 為 6 片平鋪");
        File.WriteAllText(Path.Combine(root, "FinalArt", "_Reports", "preview4b_measure.txt"), Log.ToString(), new UTF8Encoding(false));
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
