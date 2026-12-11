// Read-only QA of single-image props: size, alpha, corner transparency, content bbox, bottom contact row, horizontal seam.
using System;
using System.Drawing;
using System.Drawing.Imaging;
using System.Text;

public static class PropAnalyze
{
    public static string Run(string path)
    {
        var sb = new StringBuilder();
        using (var b = new Bitmap(path))
        {
            int w = b.Width, h = b.Height;
            var d = b.LockBits(new Rectangle(0, 0, w, h), ImageLockMode.ReadOnly, PixelFormat.Format32bppArgb);
            var p = new byte[w * h * 4];
            for (int y = 0; y < h; y++) System.Runtime.InteropServices.Marshal.Copy(d.Scan0 + y * d.Stride, p, y * w * 4, w * 4);
            b.UnlockBits(d);
            long t = 0, part = 0, op = 0; int minx = w, maxx = -1, miny = h, maxy = -1;
            for (int y = 0; y < h; y++) for (int x = 0; x < w; x++)
            {
                int a = p[(y * w + x) * 4 + 3];
                if (a == 0) t++; else if (a == 255) op++; else part++;
                if (a > 16) { if (x < minx) minx = x; if (x > maxx) maxx = x; if (y < miny) miny = y; if (y > maxy) maxy = y; }
            }
            int corners = 0; int[,] c = { { 0, 0 }, { w - 1, 0 }, { 0, h - 1 }, { w - 1, h - 1 } };
            for (int k = 0; k < 4; k++) if (p[(c[k, 1] * w + c[k, 0]) * 4 + 3] != 0) corners++;
            // bottom contact: columns with alpha>128 in the lowest content row, centre of mass of lowest 6 rows
            double bx = 0; int bc = 0; int bl = w, br = -1;
            for (int y = Math.Max(0, maxy - 5); y <= maxy; y++) for (int x = 0; x < w; x++) if (p[(y * w + x) * 4 + 3] > 128) { bx += x; bc++; if (x < bl) bl = x; if (x > br) br = x; }
            // horizontal seam (left col vs right col) for tiles
            double seam = 0; for (int y = 0; y < h; y++) { int i0 = (y * w) * 4, i1 = (y * w + w - 1) * 4; for (int ch = 0; ch < 4; ch++) seam += Math.Abs(p[i0 + ch] - p[i1 + ch]); }
            seam /= (h * 4.0);
            sb.AppendFormat("{0}: {1}x{2} {3} | transparent {4:F1}% partial {5:F1}% opaque {6:F1}% | opaque corners {7} | bbox x[{8}-{9}] y[{10}-{11}] ({12}x{13}) | base x[{14}-{15}] centre {16:F0} | L/R edge diff {17:F1}",
                System.IO.Path.GetFileName(path), w, h, b.PixelFormat, 100.0 * t / (w * h), 100.0 * part / (w * h), 100.0 * op / (w * h), corners,
                minx, maxx, miny, maxy, maxx - minx + 1, maxy - miny + 1, bl, br, bc > 0 ? bx / bc : -1, seam);
        }
        return sb.ToString();
    }
}
