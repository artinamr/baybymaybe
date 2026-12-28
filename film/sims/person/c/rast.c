/* A z-buffer rasteriser: triangles in pixels (x, y, 1/z) -> nearest triangle and barycentrics per pixel. */
#define EXP __declspec(dllexport)
int _fltused = 0;
#pragma function(memset)
void *memset(void *d, int c, unsigned long long n) { unsigned char *p = (unsigned char *)d; while (n--) *p++ = (unsigned char)c; return d; }
#pragma function(memcpy)
void *memcpy(void *d, const void *s, unsigned long long n) { unsigned char *p = (unsigned char *)d; const unsigned char *q = (const unsigned char *)s; while (n--) *p++ = *q++; return d; }
static int ifloor(float x) { int i = (int)x; return (x < i) ? i - 1 : i; }
EXP void raster(const float *v, const int *f, int nf, int W, int H, float *iz, int *tid, float *b0, float *b1) {
    for (int t = 0; t < nf; t++) {
        const float *a = v + 3 * f[3 * t], *b = v + 3 * f[3 * t + 1], *c = v + 3 * f[3 * t + 2];
        if (a[2] <= 0 || b[2] <= 0 || c[2] <= 0) continue;
        float x0 = a[0] < b[0] ? a[0] : b[0]; if (c[0] < x0) x0 = c[0];
        float x1 = a[0] > b[0] ? a[0] : b[0]; if (c[0] > x1) x1 = c[0];
        float y0 = a[1] < b[1] ? a[1] : b[1]; if (c[1] < y0) y0 = c[1];
        float y1 = a[1] > b[1] ? a[1] : b[1]; if (c[1] > y1) y1 = c[1];
        if (x1 < 0 || y1 < 0 || x0 >= W || y0 >= H) continue;
        int ix0 = ifloor(x0 - 0.5f) + 1, ix1 = ifloor(x1 - 0.5f), iy0 = ifloor(y0 - 0.5f) + 1, iy1 = ifloor(y1 - 0.5f);
        if (ix0 < 0) ix0 = 0; if (iy0 < 0) iy0 = 0; if (ix1 >= W) ix1 = W - 1; if (iy1 >= H) iy1 = H - 1;
        float d = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]);
        if (d > -1e-9f && d < 1e-9f) continue;
        float k = 1.0f / d;
        for (int y = iy0; y <= iy1; y++) {
            float py = y + 0.5f;
            for (int x = ix0; x <= ix1; x++) {
                float px = x + 0.5f;
                float w2 = ((b[0] - a[0]) * (py - a[1]) - (b[1] - a[1]) * (px - a[0])) * k;
                float w1 = ((px - a[0]) * (c[1] - a[1]) - (py - a[1]) * (c[0] - a[0])) * k;
                float w0 = 1 - w1 - w2;
                if (w0 < 0 || w1 < 0 || w2 < 0) continue;
                float z = w0 * a[2] + w1 * b[2] + w2 * c[2];
                int i = y * W + x;
                if (z > iz[i]) { iz[i] = z; tid[i] = t; b0[i] = w0; b1[i] = w1; }
            }
        }
    }
}
