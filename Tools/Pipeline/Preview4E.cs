// Stage 4E preview composer (System.Drawing). Builds FinalArt/Preview/Village_Parallax_Layers.png, Village_Buildings_Preview.png
// and the Village_Stage4E_*.png sheets. Camera panels in the layer sheet are COMPOSITES from the source PNGs with the exact
// BP_LA_ParallaxBackground formula + the L_Village instance values (not PIE captures); every other image is a HighResShot PIE capture.
// Numbers: _Reports/parallax_test4e_out.json, monitor4e_run2_extremes.json, lighthouse_*2.json, probe4e_L_Village.json.
using System;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Drawing.Imaging;
using System.Drawing.Text;
using System.IO;

public static class Preview4E
{
    static Font F(float s, bool b = false) { return new Font("Microsoft JhengHei", s, b ? FontStyle.Bold : FontStyle.Regular, GraphicsUnit.Pixel); }
    static readonly Color BG = Color.FromArgb(18, 22, 44), PANEL = Color.FromArgb(30, 36, 66), INK = Color.FromArgb(235, 232, 220), DIM = Color.FromArgb(150, 156, 185),
        GOLD = Color.FromArgb(255, 214, 120), GREEN = Color.FromArgb(140, 230, 150);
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
    static void Frame(Graphics g, Rectangle r) { using (var p = new Pen(GOLD, 2)) g.DrawRectangle(p, r); }

    class Layer { public Bitmap Img; public float P, OffX, OffZ, TileW, TileH, Scale, Fill; public int N, FillRow; }
    const float C0X = -400f, C0Z = 160f;
    static void Composite(Graphics g, Layer[] layers, float cx, float cz, float hh, Rectangle dst)
    {
        float k = dst.Width / 2000f;
        g.SetClip(dst);
        using (var br = new SolidBrush(Color.Magenta)) g.FillRectangle(br, dst);
        foreach (var L in layers)
        {
            float lx = C0X + L.OffX + (cx - C0X) * (1 - L.P), lz = C0Z + L.OffZ + (cz - C0Z) * (1 - L.P);
            float w = L.TileW * L.Scale, h = L.TileH * L.Scale;
            for (int i = 0; i < L.N; i++)
            {
                float tx = lx + (i + 0.5f) * w - L.N * w * 0.5f;
                Func<float, float> SX = x => dst.X + (x - (cx - 1000f)) * k;
                Func<float, float> SY = z => dst.Y + ((cz + hh) - z) * k;
                g.DrawImage(L.Img, RectangleF.FromLTRB(SX(tx - w / 2), SY(lz + h / 2), SX(tx + w / 2) + 0.5f, SY(lz - h / 2)), new RectangleF(0, 0, L.Img.Width, L.Img.Height), GraphicsUnit.Pixel);
                if (L.Fill > 0)
                    g.DrawImage(L.Img, RectangleF.FromLTRB(SX(tx - w / 2), SY(lz - h / 2 + 1), SX(tx + w / 2) + 0.5f, SY(lz - h / 2 - L.Fill)), new RectangleF(0, L.FillRow, L.Img.Width, 16), GraphicsUnit.Pixel);
            }
        }
        g.ResetClip(); Frame(g, dst);
    }
    static void Table(Graphics g, float x, float y, string[] hdr, int[] cw, string[][] rows, int greenFrom)
    {
        float cx = x; for (int i = 0; i < hdr.Length; i++) { Text(g, hdr[i], cx, y, 13, DIM, true); cx += cw[i]; }
        y += 22;
        foreach (var r in rows) { cx = x; for (int i = 0; i < r.Length; i++) { Text(g, r[i], cx, y, 13, i >= greenFrom ? GREEN : INK); cx += cw[i]; } y += 20; }
    }

    public static string Run(string root)
    {
        string pr = Path.Combine(root, "FinalArt", "_Processed"), outDir = Path.Combine(root, "FinalArt", "Preview"), shots = Path.Combine(root, "FinalArt", "_Reports", "shots");
        var far = new Layer { Img = Load(Path.Combine(pr, "T_LA_HD_Village_BG_Far.png")), P = 0.10f, OffX = 246, OffZ = 8, TileW = 2560, TileH = 1600, Scale = 1.1f, N = 1 };
        var mid = new Layer { Img = Load(Path.Combine(pr, "T_LA_HD_Village_BG_Mid.png")), P = 0.35f, OffX = 859, OffZ = 0, TileW = 2048, TileH = 1024, Scale = 1, N = 3, Fill = 1200, FillRow = 1000 };
        var near = new Layer { Img = Load(Path.Combine(pr, "T_LA_HD_Village_BG_Near.png")), P = 0.65f, OffX = 1596, OffZ = -110, TileW = 2048, TileH = 1024, Scale = 1, N = 3, Fill = 1200, FillRow = 1000 };
        var layers = new[] { far, mid, near };

        // ================= Village_Parallax_Layers =================
        {
            Graphics g; var bmp = Canvas(1520, 1270, "Village_Parallax_Layers — 失光村莊三層視差背景（沿用 BP_LA_ParallaxBackground）",
                "L_Village 新增 LA_ParallaxBackground，村莊數值寫在「關卡實例」上；Blueprint 預設值（森林）未改，L_Forest 檔案與 4E 前逐位元相同", out g);
            int y = 92;
            Text(g, "來源素材（FinalArt/Village → _Processed，可見像素與 Alpha 與原圖逐位元相同）", 30, y, 16, GOLD, true); y += 28;
            var infos = new[] {
                Tuple.Create(far, "Far 遠景  2560×1600 RGB（與森林夜空同一張）", "p = 0.10｜Y −900｜排序 −50｜1 張 × 縮放 1.1｜Offset (246, 8)"),
                Tuple.Create(mid, "Mid 中景  2048×1024 RGBA", "p = 0.35｜Y −700｜排序 −40｜3 張 ＋ 延伸 1200｜Offset (859, 0)"),
                Tuple.Create(near, "Near 近景  2048×1024 RGBA", "p = 0.65｜Y −500｜排序 −30｜3 張 ＋ 延伸 1200｜Offset (1596, −110)") };
            int x = 30;
            foreach (var t in infos)
            {
                var im = t.Item1.Img; float s = 460f / im.Width; var r = new Rectangle(x, y, 460, (int)(im.Height * s));
                Checker(g, r); g.DrawImage(im, r); Frame(g, r);
                Text(g, t.Item2, x, y + 300, 14, INK, true); Text(g, t.Item3, x, y + 320, 12, DIM);
                x += 490;
            }
            Text(g, "Mid / Near 左右接縫差 0；底部純色帶（Mid 第 959–1023 行、Near 第 977–1023 行）→ 延伸帶取第 1000–1015 行，只延伸純色，不拉伸房屋剪影。", 30, y + 344, 13, DIM);
            y += 380;
            Text(g, "合成示意：依 BP 公式由素材合成，非 PIE 截圖。畫面 2000×1125 UU（16:9）；洋紅色 = 未覆蓋（本圖中沒有出現）", 30, y, 16, GOLD, true); y += 30;
            var cams = new[] { Tuple.Create(-578f, 94f, "攝影機 X −578（左牆極限）"), Tuple.Create(2000f, 94f, "攝影機 X 2000（中段）"), Tuple.Create(4686f, 94f, "攝影機 X 4686（燈塔後右牆極限）") };
            x = 30;
            foreach (var c in cams)
            {
                var r = new Rectangle(x, y, 470, (int)(470 * 1125f / 2000f));
                Composite(g, layers, c.Item1, c.Item2, 562.5f, r);
                Text(g, c.Item3, x, r.Bottom + 6, 14, INK, true);
                float d = c.Item1 - (-578f);
                Text(g, string.Format("相對左牆畫面的水平位移：Far {0:0}、Mid {1:0}、Near {2:0} UU", -0.10f * d, -0.35f * d, -0.65f * d), x, r.Bottom + 26, 12, DIM);
                x += 490;
            }
            y += 265 + 56;
            var tall = new[] { Tuple.Create(2400f, 580f, "4:3｜最高點（Platform_B 跳躍，攝影機 Z 580）"), Tuple.Create(3058f, -125f, "4:3｜最低點（Pit2 墜落，攝影機 Z −125）") };
            x = 30;
            foreach (var c in tall)
            {
                var r = new Rectangle(x, y, 330, 248);
                Composite(g, layers, c.Item1, c.Item2, 750f, r);
                Text(g, c.Item3, x, r.Bottom + 6, 13, INK, true);
                x += 360;
            }
            int tx = 760, ty = y;
            Text(g, "PIE 實測視差比例（la_4d_parallax_test.py，L_Village，774 幀，實際輸入）", tx, ty, 15, GOLD, true); ty += 26;
            Table(g, tx, ty, new[] { "層", "設定 p", "畫面捲動 X", "畫面捲動 Z", "公式殘差", "Y 變化" }, new[] { 60, 80, 110, 110, 100, 80 },
                new[] { new[] { "Far", "0.10", "0.1000", "0.1000", "0.0 UU", "0" }, new[] { "Mid", "0.35", "0.3500", "0.3500", "0.0 UU", "0" }, new[] { "Near", "0.65", "0.6500", "0.6500", "0.0 UU", "0" } }, 2);
            ty += 22 + 60;
            Text(g, "瞬移 +2477.7 與 Pit2 死亡重生 −2300.0 時比例相同（無錯位）；第一關 → 第二關轉場後 InitCamera 正確 (−400, 160)", tx, ty + 4, 12, DIM); ty += 34;
            Text(g, "覆蓋最小邊距（la_4d_monitor.py，攝影機實際到達 X −578～4686、Z −125～580）", tx, ty, 15, GOLD, true); ty += 26;
            Table(g, tx, ty, new[] { "層", "目前 1145×528", "16:9", "4:3" }, new[] { 60, 150, 150, 150 },
                new[] { new[] { "Far", "144.2（左）", "144.2（左）", "93.5（下）" }, new[] { "Mid", "1150.7（左）", "1049.9（下）", "862.4（下）" }, new[] { "Near", "360.3（左）", "360.3（左）", "360.3（左）" } }, 1);
            ty += 22 + 60;
            Text(g, "單位 UU，> 0 表示背景邊緣在畫面外。Mid 用 3 張（2 張時估計邊距只有約 112 UU）。", tx, ty + 4, 12, DIM);
            y += 330;
            Text(g, "圖層順序（前 → 後）：主角（10）→ 地形／房屋（Masked，Y 0）→ 路燈／燈塔（0，Y −20）→ 光暈（−1）→ Near（−30）→ Mid（−40）→ Far（不透明，−50）", 30, y, 14, INK);
            Text(g, "舊 LA_VillageBackground、LA_VillageBackground_2 保留於關卡中，已設為不可見（Hidden in Game + Visible False），可用 la_4e_level_apply.py --revert --commit 恢復。", 30, y + 24, 14, INK);
            bmp.Save(Path.Combine(outDir, "Village_Parallax_Layers.png"), ImageFormat.Png); g.Dispose(); bmp.Dispose();
        }
        // ================= Village_Buildings_Preview =================
        {
            Graphics g; var bmp = Canvas(1520, 1070, "Village_Buildings_Preview — 正式房屋與燈塔（三種狀態）",
                "上排：來源素材（棋盤格 = 透明）；下排：PIE 實機 HighResShot 局部放大 ×1.35（燈塔三張為同一次遊玩中依序取得的狀態）", out g);
            int y = 92, x = 30;
            var src = new[] { Tuple.Create("T_LA_HD_House_Small", "House_Small 384×256（PPUU 2 → 192×128 UU）", 2f),
                              Tuple.Create("T_LA_HD_House_Tall", "House_Tall 512×512（PPUU 2 → 256×256 UU）", 2f),
                              Tuple.Create("T_LA_HD_Lighthouse_Closed", "Closed", 4f), Tuple.Create("T_LA_HD_Lighthouse_Open", "Open", 4f), Tuple.Create("T_LA_HD_Lighthouse_Lit", "Lit", 4f) };
            float k = 1.6f;   // UU -> preview px
            foreach (var s in src)
            {
                using (var im = Image.FromFile(Path.Combine(root, "FinalArt", "Village", s.Item1 + ".png")))
                {
                    float sc = s.Item1.Contains("Lighthouse") ? 2f : 1f;   // lighthouse component scale 2
                    int w = (int)(im.Width / s.Item3 * sc * k), h = (int)(im.Height / s.Item3 * sc * k);
                    var r = new Rectangle(x, y + 420 - h, w, h);
                    Checker(g, r); g.DrawImage(im, r); Frame(g, r);
                    Text(g, s.Item2, x, y + 428, 13, INK, true);
                    x += w + 30;
                }
            }
            Text(g, "（上排以實際世界尺寸等比例顯示：燈塔 48×128 UU × 元件縮放 2 = 96×256 UU，與舊佔位圖相同）", 30, y + 452, 12, DIM);
            y += 490;
            var crops = new[] { Tuple.Create("v4e_houses.png", new Rectangle(580, 30, 300, 290), "House_1 / House_2（已點亮 Lantern_1）"),
                                Tuple.Create("v4e_lh_closed.png", new Rectangle(597, 110, 180, 210), "燈塔 關閉"),
                                Tuple.Create("v4e_lh_open.png", new Rectangle(597, 110, 180, 210), "燈塔 開門（3/3 路燈）"),
                                Tuple.Create("v4e_lh_lit.png", new Rectangle(597, 110, 180, 210), "燈塔 點亮（進入後通關）") };
            x = 30;
            foreach (var c in crops)
            {
                using (var im = Image.FromFile(Path.Combine(shots, c.Item1)))
                {
                    float s = 1.35f; var r = new Rectangle(x, y, (int)(c.Item2.Width * s), (int)(c.Item2.Height * s));
                    g.DrawImage(im, r, c.Item2, GraphicsUnit.Pixel); Frame(g, r);
                    Text(g, c.Item3, x, r.Bottom + 6, 13, INK, true);
                    x += r.Width + 24;
                }
            }
            y += 420;
            Text(g, "對齊實測：House_1 / House_2 顯示範圍 = 碰撞箱（中心差 0、範圍 96×64 / 128×128 UU）；屋頂上緣在圖片第 0 行 = 碰撞頂，底部 0.5 UU 透明。", 30, y, 14);
            Text(g, "燈塔 Door 三種狀態的世界範圍皆為 Z 32.0～287.5（底部 = 地面 32）；Trigger / Blocker / Glow / 任務邏輯未改，Blocker 在開門後關閉碰撞。", 30, y + 24, 14);
            bmp.Save(Path.Combine(outDir, "Village_Buildings_Preview.png"), ImageFormat.Png); g.Dispose(); bmp.Dispose();
        }
        // ================= PIE sheets =================
        Sheet(Path.Combine(outDir, "Village_Stage4E_Start.png"), "Village_Stage4E_Start — 第二關起點", Path.Combine(shots, "v4e_start.png"),
            new[] { "攝影機 (−400, 94)：PIE 開始後原地。左牆外側由三層背景覆蓋；右側為正式房屋 House_1（矮屋）與 House_2（高屋，屋頂上有 Lantern_1）。" });
        Sheet(Path.Combine(outDir, "Village_Stage4E_Houses.png"), "Village_Stage4E_Houses — 正式房屋", Path.Combine(shots, "v4e_houses.png"),
            new[] { "攝影機 (150, 94)：房屋外觀與碰撞一致（主角可站上屋頂）；Lantern_1 已點亮，光暈在房屋後方。",
                    "背景 Near 層的深色房屋剪影位於地形後方，亮度低於正式房屋。" });
        Sheet(Path.Combine(outDir, "Village_Stage4E_Middle.png"), "Village_Stage4E_Middle — 中段（檢查點、尖刺）", Path.Combine(shots, "v4e_middle.png"),
            new[] { "攝影機 (1900, 94)：Checkpoint_1、尖刺、平台、移動平台及坑底尖刺皆清楚；坑下方由背景延伸帶填滿。" });
        Sheet(Path.Combine(outDir, "Village_Stage4E_HighPlatform.png"), "Village_Stage4E_HighPlatform — 最高平台 Platform_B", Path.Combine(shots, "v4e_high.png"),
            new[] { "攝影機 (2400, 400)：站在 Platform_B（Lantern_2）。夜空完整覆蓋上緣；PIE 實測跳到最高攝影機 Z 580 時 4:3 上下仍有邊距。" });
        Sheet(Path.Combine(outDir, "Village_Stage4E_Lighthouse_Closed.png"), "Village_Stage4E_Lighthouse_Closed — 燈塔關閉", Path.Combine(shots, "v4e_lh_closed.png"),
            new[] { "攝影機 (4200, 94)：PIE 開始後，路燈 0/3。Door = S_LA_HD_Lighthouse_Closed，Blocker 阻擋。" });
        Sheet(Path.Combine(outDir, "Village_Stage4E_Lighthouse_Open.png"), "Village_Stage4E_Lighthouse_Open — 燈塔開門", Path.Combine(shots, "v4e_lh_open.png"),
            new[] { "實際點亮 3 盞路燈後（la_4b_props.py complete）：Door = S_LA_HD_Lighthouse_Open，Blocker 碰撞關閉，尚未通關。" });
        Sheet(Path.Combine(outDir, "Village_Stage4E_Lighthouse_Lit.png"), "Village_Stage4E_Lighthouse_Lit — 燈塔點亮", Path.Combine(shots, "v4e_lh_lit.png"),
            new[] { "主角實際進入燈塔 Trigger 後通關：Door = S_LA_HD_Lighthouse_Lit，CompleteGlow 顯示。（截圖前將主角放回地面 X 4200）" });
        return "ok";
    }
    static void Sheet(string outPath, string title, string shot, string[] lines)
    {
        Graphics g; var bmp = Canvas(1145 + 60, 96 + 528 + 30 + lines.Length * 24 + 20, title, "PIE 實機畫面（HighResShot 1145×528，僅含 3D 場景；HUD 為 UMG 疊加層，不在此截圖內）", out g);
        using (var im = Image.FromFile(shot)) g.DrawImage(im, new Rectangle(30, 96, 1145, 528));
        Frame(g, new Rectangle(30, 96, 1145, 528));
        int y = 96 + 528 + 12;
        foreach (var s in lines) { Text(g, s, 30, y, 15); y += 24; }
        bmp.Save(outPath, ImageFormat.Png); g.Dispose(); bmp.Dispose();
    }
}
