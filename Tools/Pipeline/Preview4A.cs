// Stage 4A preview composer (System.Drawing). Builds FinalArt/Preview/*.png from the processed sheets + PIE screenshots.
using System;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Drawing.Text;

public static class Preview4A
{
    static Font F(float s, bool b = false) { return new Font("Microsoft JhengHei", s, b ? FontStyle.Bold : FontStyle.Regular, GraphicsUnit.Pixel); }
    static Graphics G(Bitmap b) { var g = Graphics.FromImage(b); g.InterpolationMode = InterpolationMode.HighQualityBicubic; g.SmoothingMode = SmoothingMode.AntiAlias; g.TextRenderingHint = TextRenderingHint.AntiAliasGridFit; g.PixelOffsetMode = PixelOffsetMode.HighQuality; return g; }
    static readonly Color BG = Color.FromArgb(18, 22, 44), PANEL = Color.FromArgb(30, 36, 66), INK = Color.FromArgb(235, 232, 220), DIM = Color.FromArgb(150, 156, 185);

    // frames strip: cell 256x512 shown at 'sc', foot line at y=503.5, centre line x=128, frame label
    static int Strip(Graphics g, Image sheet, int n, int x0, int y0, float sc, int[] used, string[] notes)
    {
        int cw = (int)(256 * sc), ch = (int)(512 * sc);
        for (int k = 0; k < n; k++)
        {
            int x = x0 + k * (cw + 10);
            bool on = used == null || Array.IndexOf(used, k) >= 0;
            using (var br = new SolidBrush(on ? PANEL : Color.FromArgb(26, 28, 40))) g.FillRectangle(br, x, y0, cw, ch);
            using (var hb = new HatchBrush(HatchStyle.LargeCheckerBoard, Color.FromArgb(36, 44, 78), on ? PANEL : Color.FromArgb(26, 28, 40))) g.FillRectangle(hb, x, y0, cw, ch);
            var ia = new System.Drawing.Imaging.ImageAttributes();
            if (!on) { var cm = new System.Drawing.Imaging.ColorMatrix(); cm.Matrix33 = 0.35f; ia.SetColorMatrix(cm); }
            g.DrawImage(sheet, new Rectangle(x, y0, cw, ch), k * 256, 0, 256, 512, GraphicsUnit.Pixel, ia);
            using (var p = new Pen(Color.FromArgb(200, 255, 120, 90), 1)) g.DrawLine(p, x, y0 + 503.5f * sc, x + cw, y0 + 503.5f * sc);
            using (var p = new Pen(Color.FromArgb(120, 120, 200, 255), 1) { DashStyle = DashStyle.Dash }) g.DrawLine(p, x + cw / 2f, y0, x + cw / 2f, y0 + ch);
            using (var p = new Pen(on ? Color.FromArgb(255, 214, 120) : Color.FromArgb(70, 74, 96), on ? 2 : 1)) g.DrawRectangle(p, x, y0, cw, ch);
            using (var b = new SolidBrush(on ? INK : DIM)) g.DrawString("#" + k + (notes != null && notes[k] != null ? "  " + notes[k] : ""), F(13, on), b, x + 4, y0 + ch + 4);
        }
        return n * (cw + 10);
    }
    static void Crop(Graphics g, string shot, float cx, float cy, int half, Rectangle dst, string label)
    {
        using (var im = Image.FromFile(shot))
            g.DrawImage(im, dst, new Rectangle((int)cx - half, (int)cy - half, half * 2, half * 2), GraphicsUnit.Pixel);
        using (var p = new Pen(Color.FromArgb(255, 214, 120), 2)) g.DrawRectangle(p, dst);
        using (var b = new SolidBrush(INK)) g.DrawString(label, F(14), b, dst.X, dst.Bottom + 4);
    }
    static Bitmap Canvas(int w, int h, string title, string sub, out Graphics g)
    {
        var bmp = new Bitmap(w, h); g = G(bmp); g.Clear(BG);
        using (var b = new SolidBrush(INK)) g.DrawString(title, F(26, true), b, 24, 16);
        using (var b = new SolidBrush(DIM)) g.DrawString(sub, F(15), b, 26, 54);
        return bmp;
    }
    static void Legend(Graphics g, int x, int y)
    {
        using (var p = new Pen(Color.FromArgb(255, 120, 90), 2)) g.DrawLine(p, x, y + 9, x + 24, y + 9);
        using (var b = new SolidBrush(DIM)) g.DrawString("腳底線 y=503（像素）", F(13), b, x + 30, y);
        using (var p = new Pen(Color.FromArgb(120, 200, 255), 2) { DashStyle = DashStyle.Dash }) g.DrawLine(p, x + 200, y + 9, x + 224, y + 9);
        using (var b = new SolidBrush(DIM)) g.DrawString("格子中心 / Pivot（Center Center）", F(13), b, x + 230, y);
    }

    // args: processedDir rawDir previewDir placeholderShot
    public static string Run(string proc, string raw, string outDir, string phShot)
    {
        const float S = 0.572f;   // px per UU in the 1144px PIE capture (ortho width 2000)
        Graphics g; Bitmap bmp;
        // ---------- Idle ----------
        using (var sheet = Image.FromFile(proc + "\\T_LA_HD_Player_Idle.png"))
        {
            bmp = Canvas(1240, 760, "Player Idle — FB_LA_HD_Player_Idle", "4 影格 · 6 FPS 循環 · 256×512 px/格 · PPUU 8 · Sprite 縮放 2 → 每格 64×128 UU · Pivot Center Center · Trilinear", out g);
            Strip(g, sheet, 4, 24, 96, 0.5f, null, null);
            Legend(g, 24, 392);
            Crop(g, raw + "\\idle.png", 572, 297, 60, new Rectangle(600, 96, 290, 290), "遊戲內（PIE，L_Forest）放大 ×2.4");
            // size comparison: placeholder screenshot vs HD (same camera, player centred)
            Crop(g, phShot, 572, 297, 60, new Rectangle(600, 440, 290, 290), "暫代版（第三階段截圖）同倍率");
            Crop(g, raw + "\\idle.png", 572, 297, 60, new Rectangle(920, 440, 290, 290), "正式版 HD 同倍率");
            using (var b = new SolidBrush(DIM))
                g.DrawString("可見高度：暫代約 124 UU → 正式約 93 UU（約 75%）\n膠囊碰撞 44×120 UU 未變更；腳底與膠囊底差 −1.9 UU\n左右翻轉沿用 SetControlRotation（素材面向右）", F(14), b, 24, 440);
            g.Dispose(); bmp.Save(outDir + "\\Player_Idle_Preview.png"); bmp.Dispose();
        }
        // ---------- Run ----------
        using (var sheet = Image.FromFile(proc + "\\T_LA_HD_Player_Run.png"))
        {
            bmp = Canvas(1240, 720, "Player Run — FB_LA_HD_Player_Run", "8 影格 · 12 FPS 循環 · 由左至右 · 每格 64×128 UU · #2 為雙腳離地的跨步影格（設計如此）", out g);
            Strip(g, sheet, 8, 24, 96, 0.5f, null, null);
            Legend(g, 24, 380);
            Crop(g, raw + "\\run.png", 572 + (-80.0f + 158.3f) * S, 297, 60, new Rectangle(24, 412, 250, 250), "遊戲內：向右跑（第 7 格）");
            Crop(g, raw + "\\runleft.png", 572 + (-119.9f + 41.6f) * S, 297, 60, new Rectangle(300, 412, 250, 250), "遊戲內：向左跑（自動翻轉）");
            using (var b = new SolidBrush(DIM))
                g.DrawString("PIE 實測（注入真實輸入）：\n· 8 個影格全部播放，無舊動畫\n· 向右 yaw 0°／向左 yaw 180°\n· 速度 550（不變），腳底穩定在地面\n· 各格腳底中心 X 96–174 px 隨跨步\n  變化，頭部中心 121–134 px（穩定）", F(14), b, 600, 420);
            g.Dispose(); bmp.Save(outDir + "\\Player_Run_Preview.png"); bmp.Dispose();
        }
        // ---------- Jump ----------
        using (var sheet = Image.FromFile(proc + "\\T_LA_HD_Player_Jump.png"))
        {
            bmp = Canvas(1240, 560, "Player Jump — FB_LA_HD_Player_Jump", "Flipbook 只使用第 1 格（空中姿態）· 第 0 格蹲身已切成 Sprite 保留，未放入 Flipbook · 上升與下落共用", out g);
            Strip(g, sheet, 2, 24, 96, 0.75f, new[] { 1 }, new[] { "蹲身（保留未使用）", "空中（Jump 使用）" });
            Crop(g, raw + "\\jump.png", 572 + (-166.0f + 236.7f) * S, 297 - (279.1f - 210.0f) * S, 60, new Rectangle(460, 96, 300, 300), "遊戲內：跳躍最高點附近");
            using (var b = new SolidBrush(DIM))
                g.DrawString("PIE 實測：\n· 跳躍高度 204.0 UU\n  （= jumpZ 1000²／(2×980×2.5)，數值未變）\n· 空中只顯示 Jump，不會反覆蹲身\n· 落地切回 Idle／Run\n· 森林跳躍路線 14/14 段通過", F(15), b, 800, 110);
            g.Dispose(); bmp.Save(outDir + "\\Player_Jump_Preview.png"); bmp.Dispose();
        }
        // ---------- Gameplay (full PIE captures, caption bar) ----------
        foreach (var p in new[] { new[] { "forest_gameplay.png", "Forest_Gameplay_Preview.png", "L_Forest（沉睡森林）· 正式主角跳躍中 · 其他場景與道具仍為暫代素材" },
                                  new[] { "village_gameplay.png", "Village_Gameplay_Preview.png", "L_Village（失光村莊）· 正式主角站在 Lantern_2 前方（暫代版曾被路燈遮住）· 其他素材仍為暫代" } })
        {
            using (var im = Image.FromFile(raw + "\\" + p[0]))
            {
                bmp = new Bitmap(im.Width, im.Height - 34 + 40); g = G(bmp); g.Clear(BG);
                g.DrawImage(im, new Rectangle(0, 0, im.Width, im.Height - 34), new Rectangle(0, 34, im.Width, im.Height - 34), GraphicsUnit.Pixel);
                using (var b = new SolidBrush(INK)) g.DrawString(p[2], F(16), b, 12, im.Height - 34 + 9);
                g.Dispose(); bmp.Save(outDir + "\\" + p[1]); bmp.Dispose();
            }
        }
        return "ok";
    }
}
