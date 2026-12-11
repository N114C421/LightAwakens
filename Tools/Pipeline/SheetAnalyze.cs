// Per-frame analysis of a horizontal sprite sheet (read-only). Used for character QA.
using System;
using System.Drawing;
using System.Drawing.Imaging;
using System.Text;

public static class SheetAnalyze
{
    public static string Run(string path, int cellW, int cellH)
    {
        var sb = new StringBuilder();
        using (var src = new Bitmap(path))
        {
            sb.AppendLine(string.Format("{0}: {1}x{2} pixelformat={3} frames={4}", System.IO.Path.GetFileName(path), src.Width, src.Height, src.PixelFormat, src.Width / cellW));
            var d = src.LockBits(new Rectangle(0, 0, src.Width, src.Height), ImageLockMode.ReadOnly, PixelFormat.Format32bppArgb);
            var p = new byte[d.Stride * src.Height];
            System.Runtime.InteropServices.Marshal.Copy(d.Scan0, p, 0, p.Length);
            src.UnlockBits(d);
            int stride = d.Stride;
            long transparent = 0, partial = 0, opaque = 0, fringeDark = 0, fringeLight = 0;
            for (int y = 0; y < src.Height; y++) for (int x = 0; x < src.Width; x++)
            {
                int i = y * stride + x * 4; int a = p[i + 3];
                if (a == 0) transparent++; else if (a == 255) opaque++; else
                {
                    partial++;
                    int lum = (p[i] + p[i + 1] + p[i + 2]) / 3;
                    if (a < 128 && lum < 25) fringeDark++;
                    if (a < 128 && lum > 230) fringeLight++;
                }
            }
            long n = (long)src.Width * src.Height;
            sb.AppendLine(string.Format("  alpha: transparent {0:F1}%  partial {1:F2}%  opaque {2:F1}%  | low-alpha edge pixels: near-black {3}  near-white {4}",
                100.0 * transparent / n, 100.0 * partial / n, 100.0 * opaque / n, fringeDark, fringeLight));
            // corners of every cell must be transparent (no baked background / box)
            int boxCells = 0;
            for (int k = 0; k < src.Width / cellW; k++)
            {
                int x0 = k * cellW;
                int[,] c = { { x0, 0 }, { x0 + cellW - 1, 0 }, { x0, cellH - 1 }, { x0 + cellW - 1, cellH - 1 } };
                for (int j = 0; j < 4; j++) if (p[c[j, 1] * stride + c[j, 0] * 4 + 3] != 0) { boxCells++; break; }
            }
            sb.AppendLine("  cells with non-transparent corners (box/background): " + boxCells);
            for (int k = 0; k < src.Width / cellW; k++)
            {
                int minx = 9999, maxx = -1, miny = 9999, maxy = -1;
                for (int y = 0; y < cellH; y++) for (int x = 0; x < cellW; x++)
                    if (p[y * stride + (k * cellW + x) * 4 + 3] > 16) { if (x < minx) minx = x; if (x > maxx) maxx = x; if (y < miny) miny = y; if (y > maxy) maxy = y; }
                // feet: horizontal centre of opaque pixels in the bottom 24 rows of content
                double fx = 0; int fc = 0;
                for (int y = Math.Max(0, maxy - 24); y <= maxy; y++) for (int x = 0; x < cellW; x++)
                    if (p[y * stride + (k * cellW + x) * 4 + 3] > 128) { fx += x; fc++; }
                // body centre: opaque pixels in the middle band (rows 45%-75% of content height) excluding the far right (lantern)
                double bx = 0; int bc = 0; int y1 = miny + (int)((maxy - miny) * 0.15), y2 = miny + (int)((maxy - miny) * 0.45);
                for (int y = y1; y <= y2; y++) for (int x = 0; x < cellW; x++)
                    if (p[y * stride + (k * cellW + x) * 4 + 3] > 128) { bx += x; bc++; }
                bool touch = minx <= 0 || miny <= 0 || maxx >= cellW - 1 || maxy >= cellH - 1;
                sb.AppendLine(string.Format("  frame {0}: bbox x[{1}-{2}] y[{3}-{4}] size {5}x{6} | feet bottom y={4} feetCentreX={7:F0} hoodCentreX={8:F0} | touches cell edge: {9}",
                    k, minx, maxx, miny, maxy, maxx - minx + 1, maxy - miny + 1, fc > 0 ? fx / fc : -1, bc > 0 ? bx / bc : -1, touch));
            }
        }
        return sb.ToString();
    }
}
