// Stage 4C read-only QA of terrain PNGs: alpha stats, first solid row (top surface), solid columns at both ends,
// RGB of transparent pixels (black-fringe risk), and seam colour differences between tile edges.
using System;
using System.Drawing;
using System.Drawing.Imaging;
using System.IO;
using System.Linq;
using System.Text;

public static class TerrainAnalyze
{
    class Img { public int W, H; public byte[] P; public string N; }
    static Img Load(string path)
    {
        using (var b = new Bitmap(path))
        {
            var i = new Img { W = b.Width, H = b.Height, N = Path.GetFileNameWithoutExtension(path) };
            var d = b.LockBits(new Rectangle(0, 0, i.W, i.H), ImageLockMode.ReadOnly, PixelFormat.Format32bppArgb);
            i.P = new byte[i.W * i.H * 4];
            for (int y = 0; y < i.H; y++) System.Runtime.InteropServices.Marshal.Copy(d.Scan0 + y * d.Stride, i.P, y * i.W * 4, i.W * 4);
            b.UnlockBits(d); return i;
        }
    }
    static int A(Img i, int x, int y) { return i.P[(y * i.W + x) * 4 + 3]; }
    static double ColDiff(Img a, int xa, Img b, int xb)   // mean |RGB| diff of two columns (premultiplied by alpha>0 both)
    {
        double s = 0; int n = 0; int h = Math.Min(a.H, b.H);
        for (int y = 0; y < h; y++)
        {
            int ia = (y * a.W + xa) * 4, ib = (y * b.W + xb) * 4;
            if (a.P[ia + 3] < 128 || b.P[ib + 3] < 128) continue;
            s += Math.Abs(a.P[ia] - b.P[ib]) + Math.Abs(a.P[ia + 1] - b.P[ib + 1]) + Math.Abs(a.P[ia + 2] - b.P[ib + 2]); n++;
        }
        return n > 0 ? s / (3.0 * n) : -1;
    }
    static double RowDiff(Img a, int ya, Img b, int yb)
    {
        double s = 0; int n = 0; int w = Math.Min(a.W, b.W);
        for (int x = 0; x < w; x++)
        {
            int ia = (ya * a.W + x) * 4, ib = (yb * b.W + x) * 4;
            if (a.P[ia + 3] < 128 || b.P[ib + 3] < 128) continue;
            s += Math.Abs(a.P[ia] - b.P[ib]) + Math.Abs(a.P[ia + 1] - b.P[ib + 1]) + Math.Abs(a.P[ia + 2] - b.P[ib + 2]); n++;
        }
        return n > 0 ? s / (3.0 * n) : -1;
    }
    public static string Run(string dir)
    {
        var sb = new StringBuilder();
        var names = new[] { "Ground_Top", "Ground_EdgeL", "Ground_EdgeR", "Wall_Tile", "Platform_L", "Platform_M", "Platform_R", "MovingPlatform" };
        var I = new System.Collections.Generic.Dictionary<string, Img>();
        foreach (var n in names) I[n] = Load(Path.Combine(dir, "T_LA_HD_" + n + ".png"));
        foreach (var n in names)
        {
            var i = I[n]; long t = 0, part = 0, op = 0; double tr = 0; long trn = 0;
            for (int k = 0; k < i.W * i.H; k++)
            {
                int a = i.P[k * 4 + 3]; if (a == 0) { t++; tr += i.P[k * 4] + i.P[k * 4 + 1] + i.P[k * 4 + 2]; trn++; } else if (a == 255) op++; else part++;
            }
            // row coverage: fraction of columns with alpha>=128
            Func<int, double> rowCov = y => { int c = 0; for (int x = 0; x < i.W; x++) if (A(i, x, y) >= 128) c++; return c / (double)i.W; };
            Func<int, double> colCov = x => { int c = 0; for (int y = 0; y < i.H; y++) if (A(i, x, y) >= 128) c++; return c / (double)i.H; };
            int firstAny = -1, firstHalf = -1, firstFull = -1, lastAny = -1;
            for (int y = 0; y < i.H; y++) { double c = rowCov(y); if (c > 0 && firstAny < 0) firstAny = y; if (c >= 0.5 && firstHalf < 0) firstHalf = y; if (c >= 0.98 && firstFull < 0) firstFull = y; if (c > 0) lastAny = y; }
            int leftAny = -1, rightAny = -1, leftHalf = -1, rightHalf = -1;
            for (int x = 0; x < i.W; x++) { double c = colCov(x); if (c > 0 && leftAny < 0) leftAny = x; if (c > 0) rightAny = x; if (c >= 0.5 && leftHalf < 0) leftHalf = x; if (c >= 0.5) rightHalf = x; }
            sb.AppendFormat("{0,-15} {1}x{2} transparent {3:P1} partial {4:P1} opaque {5:P1} | transparent RGB avg {6:0} | rows: firstAny {7} first>=50% {8} first>=98% {9} lastAny {10} | cols: any {11}..{12}  >=50% {13}..{14}\n",
                n, i.W, i.H, t / (double)(i.W * i.H), part / (double)(i.W * i.H), op / (double)(i.W * i.H), trn > 0 ? tr / (3.0 * trn) : -1,
                firstAny, firstHalf, firstFull, lastAny, leftAny, rightAny, leftHalf, rightHalf);
            sb.AppendFormat("{0,-15} row coverage y0..7: {1}\n", "", string.Join(" ", new[] { 0, 1, 2, 3, 4, 5, 6, 7 }.Select(y => rowCov(Math.Min(y, i.H - 1)).ToString("0.00"))));
        }
        // seams
        Func<Img, double> innerCol = i => { double s = 0; for (int x = 0; x < i.W - 1; x++) s += ColDiff(i, x, i, x + 1); return s / (i.W - 1); };
        Func<Img, double> innerRow = i => { double s = 0; for (int y = 0; y < i.H - 1; y++) s += RowDiff(i, y, i, y + 1); return s / (i.H - 1); };
        var g = I["Ground_Top"]; var w = I["Wall_Tile"]; var m = I["Platform_M"];
        sb.AppendFormat("seam Ground_Top right->left wrap: {0:0.0} (avg adjacent-column diff {1:0.0})\n", ColDiff(g, g.W - 1, g, 0), innerCol(g));
        sb.AppendFormat("seam Ground_Top col128->col0 (half-crop end): {0:0.0}\n", ColDiff(g, 127, g, 0));
        sb.AppendFormat("seam EdgeL right -> Top left: {0:0.0} ; Top right -> EdgeR left: {1:0.0}\n", ColDiff(I["Ground_EdgeL"], 127, g, 0), ColDiff(g, g.W - 1, I["Ground_EdgeR"], 0));
        sb.AppendFormat("seam Wall bottom->top wrap: {0:0.0} (avg adjacent-row diff {1:0.0})\n", RowDiff(w, w.H - 1, w, 0), innerRow(w));
        sb.AppendFormat("seam Platform_M wrap: {0:0.0} (avg adjacent-col {1:0.0}) ; L->M {2:0.0} ; M->R {3:0.0} ; L->R(direct) {4:0.0}\n", ColDiff(m, m.W - 1, m, 0), innerCol(m),
            ColDiff(I["Platform_L"], 31, m, 0), ColDiff(m, m.W - 1, I["Platform_R"], 0), ColDiff(I["Platform_L"], 31, I["Platform_R"], 0));
        return sb.ToString();
    }
}
