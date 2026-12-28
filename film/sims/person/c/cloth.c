/*
 * Cloth: small-step XPBD. Woven panels as grids of points; near-rigid threads,
 * soft shear, quadratic bending, contact with a moving body (nearest triangle,
 * walked from step to step), layer-on-layer contact, friction in both.
 * Freestanding: no C library, no allocation; Python hands over every buffer.
 */
#include <immintrin.h>
#define EXP __declspec(dllexport)
typedef double R;
typedef long long I64;
int _fltused = 0;
#pragma function(memset)
void *memset(void *d, int c, unsigned long long n) { unsigned char *p = (unsigned char *)d; while (n--) *p++ = (unsigned char)c; return d; }
#pragma function(memcpy)
void *memcpy(void *d, const void *s, unsigned long long n) { unsigned char *p = (unsigned char *)d; const unsigned char *q = (const unsigned char *)s; while (n--) *p++ = *q++; return d; }
static __forceinline R rsqrt_(R x) { return _mm_cvtsd_f64(_mm_sqrt_sd(_mm_setzero_pd(), _mm_set_sd(x))); }
static __forceinline R dmin(R a, R b) { return a < b ? a : b; }
static __forceinline R dmax(R a, R b) { return a > b ? a : b; }
static __forceinline R dabs(R a) { return a < 0 ? -a : a; }
static __forceinline int ifloor(R x) { int i = (int)x; return (x < i) ? i - 1 : i; }

/* closest point of triangle abc to p: barycentrics into b[3]; returns squared distance; e = which edge/corner it is on (-1: inside) */
static R closest(const R *p, const R *a, const R *b, const R *c, R *w, int *e) {
    R abx = b[0] - a[0], aby = b[1] - a[1], abz = b[2] - a[2], acx = c[0] - a[0], acy = c[1] - a[1], acz = c[2] - a[2];
    R apx = p[0] - a[0], apy = p[1] - a[1], apz = p[2] - a[2];
    R d1 = abx * apx + aby * apy + abz * apz, d2 = acx * apx + acy * apy + acz * apz;
    R u, v, t;
    if (d1 <= 0 && d2 <= 0) { w[0] = 1; w[1] = 0; w[2] = 0; *e = d1 > d2 ? 0 : 2; goto out; }
    {
        R bpx = p[0] - b[0], bpy = p[1] - b[1], bpz = p[2] - b[2];
        R d3 = abx * bpx + aby * bpy + abz * bpz, d4 = acx * bpx + acy * bpy + acz * bpz;
        if (d3 >= 0 && d4 <= d3) { w[0] = 0; w[1] = 1; w[2] = 0; *e = (d4 - d3) > -d3 ? 1 : 0; goto out; }
        R vc = d1 * d4 - d3 * d2;
        if (vc <= 0 && d1 >= 0 && d3 <= 0) { t = d1 / (d1 - d3 + 1e-30); w[0] = 1 - t; w[1] = t; w[2] = 0; *e = 0; goto out; }
        R cpx = p[0] - c[0], cpy = p[1] - c[1], cpz = p[2] - c[2];
        R d5 = abx * cpx + aby * cpy + abz * cpz, d6 = acx * cpx + acy * cpy + acz * cpz;
        if (d6 >= 0 && d5 <= d6) { w[0] = 0; w[1] = 0; w[2] = 1; *e = (d5 - d6) > -d6 ? 1 : 2; goto out; }
        R vb = d5 * d2 - d1 * d6;
        if (vb <= 0 && d2 >= 0 && d6 <= 0) { t = d2 / (d2 - d6 + 1e-30); w[0] = 1 - t; w[1] = 0; w[2] = t; *e = 2; goto out; }
        R va = d3 * d6 - d5 * d4;
        if (va <= 0 && (d4 - d3) >= 0 && (d5 - d6) >= 0) { t = (d4 - d3) / ((d4 - d3) + (d5 - d6) + 1e-30); w[0] = 0; w[1] = 1 - t; w[2] = t; *e = 1; goto out; }
        R k = 1.0 / (va + vb + vc + 1e-30);
        v = vb * k; u = vc * k;
        w[0] = 1 - v - u; w[1] = v; w[2] = u; *e = -1;
    }
out:;
    R x = w[0] * a[0] + w[1] * b[0] + w[2] * c[0] - p[0], y = w[0] * a[1] + w[1] * b[1] + w[2] * c[1] - p[1], z = w[0] * a[2] + w[1] * b[2] + w[2] * c[2] - p[2];
    return x * x + y * y + z * z;
}

EXP void vnormals(int nv, const R *v, int nt, const int *t, R *n) {
    memset(n, 0, sizeof(R) * 3 * nv);
    for (int i = 0; i < nt; i++) {
        const R *a = v + 3 * t[3 * i], *b = v + 3 * t[3 * i + 1], *c = v + 3 * t[3 * i + 2];
        R x1 = b[0] - a[0], y1 = b[1] - a[1], z1 = b[2] - a[2], x2 = c[0] - a[0], y2 = c[1] - a[1], z2 = c[2] - a[2];
        R nx = y1 * z2 - z1 * y2, ny = z1 * x2 - x1 * z2, nz = x1 * y2 - y1 * x2;
        for (int k = 0; k < 3; k++) { R *q = n + 3 * t[3 * i + k]; q[0] += nx; q[1] += ny; q[2] += nz; }
    }
    for (int i = 0; i < nv; i++) { R *q = n + 3 * i; R l = rsqrt_(q[0] * q[0] + q[1] * q[1] + q[2] * q[2]); if (l > 1e-20) { q[0] /= l; q[1] /= l; q[2] /= l; } }
}

/* triangle neighbours: adj[3t+e] = the triangle across edge e (e: 0 ab, 1 bc, 2 ca) or -1. head/next: hash scratch of size nv / 3nt. */
EXP void adjacency(int nv, int nt, const int *t, int *adj, int *head, int *next) {
    for (int i = 0; i < nv; i++) head[i] = -1;
    for (int i = 0; i < 3 * nt; i++) adj[i] = -1;
    for (int i = 0; i < nt; i++) for (int e = 0; e < 3; e++) {
        int a = t[3 * i + e], b = t[3 * i + (e + 1) % 3], lo = a < b ? a : b, hi = a < b ? b : a;
        int h = head[lo];
        while (h >= 0) {
            int j = h / 3, f = h % 3, c = t[3 * j + f], d = t[3 * j + (f + 1) % 3];
            int hh = c < d ? d : c;
            if (hh == hi && adj[h] < 0) { adj[h] = i; adj[3 * i + e] = j; break; }
            h = next[h];
        }
        if (h < 0) { next[3 * i + e] = head[lo]; head[lo] = 3 * i + e; }
    }
}

#define HS (1 << 18)
static unsigned hkey(int x, int y, int z) { return ((unsigned)(x * 73856093) ^ (unsigned)(y * 19349663) ^ (unsigned)(z * 83492791)) & (HS - 1); }

/*
 * For every point the nearest triangle within `rad` (or -1). start: HS+1 ints; items: cap ints.
 * mask: which triangles a point may touch (bit sets: point's bits & triangle's bits must be non-zero).
 * Returns the number of items needed (more than cap: nothing was done).
 */
EXP int nearest(int np, const R *p, const unsigned char *pm, int nv, const R *v, int nt, const int *t, const unsigned char *tm, const R *vn, R rad, R deep, int *start, int *items, int cap, int *tri, R *dist, R *ball) {
    R cs = rad, ic = 1.0 / cs;
    for (int i = 0; i < nt; i++) {
        const R *a = v + 3 * t[3 * i], *b = v + 3 * t[3 * i + 1], *c = v + 3 * t[3 * i + 2];
        R x = (a[0] + b[0] + c[0]) / 3, y = (a[1] + b[1] + c[1]) / 3, z = (a[2] + b[2] + c[2]) / 3;
        R r = dmax((a[0] - x) * (a[0] - x) + (a[1] - y) * (a[1] - y) + (a[2] - z) * (a[2] - z), dmax((b[0] - x) * (b[0] - x) + (b[1] - y) * (b[1] - y) + (b[2] - z) * (b[2] - z), (c[0] - x) * (c[0] - x) + (c[1] - y) * (c[1] - y) + (c[2] - z) * (c[2] - z)));
        ball[4 * i] = x; ball[4 * i + 1] = y; ball[4 * i + 2] = z; ball[4 * i + 3] = rsqrt_(r);
    }
    memset(start, 0, sizeof(int) * (HS + 1));
    int total = 0;
    for (int pass = 0; pass < 2; pass++) {
        for (int i = 0; i < nt; i++) {
            const R *a = v + 3 * t[3 * i], *b = v + 3 * t[3 * i + 1], *c = v + 3 * t[3 * i + 2];
            int lo[3], hi[3];
            for (int k = 0; k < 3; k++) {
                R x0 = dmin(a[k], dmin(b[k], c[k])) - rad, x1 = dmax(a[k], dmax(b[k], c[k])) + rad;
                lo[k] = ifloor(x0 * ic); hi[k] = ifloor(x1 * ic);
            }
            for (int x = lo[0]; x <= hi[0]; x++) for (int y = lo[1]; y <= hi[1]; y++) for (int z = lo[2]; z <= hi[2]; z++) {
                unsigned h = hkey(x, y, z);
                if (pass == 0) { start[h]++; total++; } else items[--start[h]] = i;
            }
        }
        if (pass == 0) {
            if (total > cap) return total;
            int s = 0;
            for (int h = 0; h < HS; h++) { s += start[h]; start[h] = s; }
            start[HS] = s;
        }
    }
    for (int i = 0; i < np; i++) {
        const R *q = p + 3 * i;
        unsigned h = hkey(ifloor(q[0] * ic), ifloor(q[1] * ic), ifloor(q[2] * ic));
        R best = rad * rad; int bt = -1; R bs = 0, br = rad;
        for (int s = start[h]; s < start[h + 1]; s++) {
            int j = items[s];
            if (!(tm[j] & pm[i])) continue;
            { const R *B = ball + 4 * j; R x = q[0] - B[0], y = q[1] - B[1], z = q[2] - B[2], m = br + B[3]; if (x * x + y * y + z * z >= m * m) continue; }
            const R *a = v + 3 * t[3 * j], *b = v + 3 * t[3 * j + 1], *c = v + 3 * t[3 * j + 2];
            R w[3]; int e;
            /* quick reject by the first corner */
            R d = closest(q, a, b, c, w, &e);
            if (d >= best) continue;
            const R *na = vn + 3 * t[3 * j], *nb = vn + 3 * t[3 * j + 1], *nc = vn + 3 * t[3 * j + 2];
            R sx = 0;
            for (int k = 0; k < 3; k++) sx += (q[k] - w[0] * a[k] - w[1] * b[k] - w[2] * c[k]) * (w[0] * na[k] + w[1] * nb[k] + w[2] * nc[k]);
            if (sx < 0 && d > deep * deep) continue;      /* that far inside: it belongs to another part */
            best = d; bt = j; bs = sx; br = rsqrt_(d);
        }
        tri[i] = bt; dist[i] = bt < 0 ? 1e9 : (bs < 0 ? -rsqrt_(best) : rsqrt_(best));
    }
    return total;
}

typedef struct {
    int n; R *x, *v, *w; R *p, *q;                       /* points: place, speed, inverse mass, scratch */
    int npin; int *pin; R *pin0, *pin1;                     /* held points: where, at the start and the end */
    int nd; int *di; R *dl, *ds, *dc;                       /* threads and shear: pairs, length, compliance long and short */
    int nb; int *bi; R *bk, *bw;                            /* bending: triples, compliance, weights of the two ends */
    int nt; int *ti; R *tl;                                 /* tethers: pairs, longest */
    int nbv; R *b0, *b1, *n0, *n1; int nbt; int *bt; int *badj; unsigned char *bm;      /* the body, start and end */
    unsigned char *pm; R *thick; int *tri; R *dist; R rad, deep;                        /* contact */
    int *start, *items; int cap;
    R mu, muself, selft; R *rest;                           /* friction; layers: distance between, places in the pattern's own first shape */
    int *sstart, *sitems, *nstart, *nitems; int ncap;       /* scratch for layers */
    R *g; R drag; R *wind; R bdamp; R vmax;
    R floorz;
    int layers;                                             /* 0: no layer contact */
    int stat[8]; R rstat[8];
    int *kin, *kins;                                        /* each point's own neighbours in the cloth (later ones only) */
    R *ball; R *bn;                                         /* scratch: balls round the triangles; the body now, a step ago, and its normals */
    R *wp;                                                  /* the speed of the body beside each point (or 0: the wind for all) */
    R visc;                                                 /* the cloth's own friction: how much of a difference in speed a thread takes out in a step */
    int calm;                                               /* 1: a push out of a contact is a place, not a speed */
    int bmode;                                              /* bending: 0 one way, 1 there and back, 2 all at once */
} S;

/* pairs of points of different layers near each other, for the next few steps */
static int pairs(S *s, R reach) {
    R cs = reach, ic = 1.0 / cs;
    int n = s->n;
    memset(s->sstart, 0, sizeof(int) * (HS + 1));
    for (int i = 0; i < n; i++) { const R *q = s->p + 3 * i; s->sstart[hkey(ifloor(q[0] * ic), ifloor(q[1] * ic), ifloor(q[2] * ic))]++; }
    int c = 0;
    for (int h = 0; h < HS; h++) { c += s->sstart[h]; s->sstart[h] = c; }
    s->sstart[HS] = c;
    for (int i = n - 1; i >= 0; i--) { const R *q = s->p + 3 * i; s->sitems[--s->sstart[hkey(ifloor(q[0] * ic), ifloor(q[1] * ic), ifloor(q[2] * ic))]] = i; }
    int m = 0;
    R r2 = reach * reach;
    for (int i = 0; i < n; i++) {
        s->nstart[i] = m;
        const R *q = s->p + 3 * i;
        int cx = ifloor(q[0] * ic), cy = ifloor(q[1] * ic), cz = ifloor(q[2] * ic);
        for (int x = cx - 1; x <= cx + 1; x++) for (int y = cy - 1; y <= cy + 1; y++) for (int z = cz - 1; z <= cz + 1; z++) {
            unsigned h = hkey(x, y, z);
            if (s->sstart[h] == s->sstart[h + 1]) continue;
            for (int k = s->sstart[h]; k < s->sstart[h + 1]; k++) {
                int j = s->sitems[k];
                if (j <= i) continue;
                const R *o = s->p + 3 * j;
                R dx = q[0] - o[0], dy = q[1] - o[1], dz = q[2] - o[2];
                if (dx * dx + dy * dy + dz * dz > r2) continue;
                int own = 0;
                for (int c = s->kin[i]; c < s->kin[i + 1]; c++) if (s->kins[c] == j) { own = 1; break; }
                if (own) continue;
                if (m < s->ncap) s->nitems[m] = j;
                m++;
            }
        }
    }
    s->nstart[n] = m < s->ncap ? m : s->ncap;
    return m;
}

EXP int step(S *s, R dtf, int sub, int iters, int every) {
    int n = s->n;
    R dt = dtf / sub, idt = 1.0 / dt, a2 = idt * idt;
    R *x = s->x, *v = s->v, *p = s->p, *w = s->w, *q = s->q;
    R keep = 1.0 / (1.0 + s->drag * dt);
    int worst = 0, npairs = 0;
    R deepest = 0;
    for (int k = 0; k < sub; k++) {
        R t0 = (R)k / sub, t1 = (R)(k + 1) / sub;
        /* move */
        for (int i = 0; i < n; i++) {
            if (w[i] == 0) { p[3 * i] = x[3 * i]; p[3 * i + 1] = x[3 * i + 1]; p[3 * i + 2] = x[3 * i + 2]; continue; }
            for (int c = 0; c < 3; c++) {
                R u = v[3 * i + c] + dt * s->g[c];
                R wd = s->wp ? s->wp[3 * i + c] : s->wind[c];
                u = wd + (u - wd) * keep;
                p[3 * i + c] = x[3 * i + c] + dt * u;
            }
        }
        for (int i = 0; i < s->npin; i++) for (int c = 0; c < 3; c++) p[3 * s->pin[i] + c] = s->pin0[3 * i + c] * (1 - t1) + s->pin1[3 * i + c] * t1;
        for (int it = 0; it < iters; it++) {
            /* tethers: a thread is never longer than it is */
            for (int d = 0; d < s->nt; d++) {
                int i = s->ti[2 * d], j = s->ti[2 * d + 1];
                R wi = w[i], wj = w[j], ws = wi + wj;
                if (ws == 0) continue;
                R dx = p[3 * i] - p[3 * j], dy = p[3 * i + 1] - p[3 * j + 1], dz = p[3 * i + 2] - p[3 * j + 2];
                R l2 = dx * dx + dy * dy + dz * dz, L = s->tl[d];
                if (l2 <= L * L) continue;
                R l = rsqrt_(l2), f = (l - L) / (l * ws);
                p[3 * i] -= dx * f * wi; p[3 * i + 1] -= dy * f * wi; p[3 * i + 2] -= dz * f * wi;
                p[3 * j] += dx * f * wj; p[3 * j + 1] += dy * f * wj; p[3 * j + 2] += dz * f * wj;
            }
            /* threads and shear, forwards then backwards */
            for (int dd = 0; dd < s->nd; dd++) {
                int d = ((k + it) & 1) ? s->nd - 1 - dd : dd;
                int i = s->di[2 * d], j = s->di[2 * d + 1];
                R wi = w[i], wj = w[j], ws = wi + wj;
                if (ws == 0) continue;
                R dx = p[3 * i] - p[3 * j], dy = p[3 * i + 1] - p[3 * j + 1], dz = p[3 * i + 2] - p[3 * j + 2];
                R l = rsqrt_(dx * dx + dy * dy + dz * dz) + 1e-12, C = l - s->dl[d];
                R al = (C > 0 ? s->ds[d] : s->dc[d]) * a2;
                R f = C / ((ws + al) * l);
                p[3 * i] -= dx * f * wi; p[3 * i + 1] -= dy * f * wi; p[3 * i + 2] -= dz * f * wi;
                p[3 * j] += dx * f * wj; p[3 * j + 1] += dy * f * wj; p[3 * j + 2] += dz * f * wj;
            }
            /* bending: the middle point stays between its two neighbours (one way, then the other: always the same way drives waves along) */
            if (s->bmode < 2) for (int dd = 0; dd < s->nb; dd++) {
                int d = (s->bmode && ((k + it) & 1)) ? s->nb - 1 - dd : dd;
                int i = s->bi[3 * d], j = s->bi[3 * d + 1], m = s->bi[3 * d + 2];
                R a = s->bw[2 * d], b = s->bw[2 * d + 1];
                R wi = w[i], wj = w[j], wm = w[m];
                R ws = a * a * wi + wj + b * b * wm;
                if (ws == 0) continue;
                R f = 1.0 / (ws + s->bk[d] * a2);
                for (int c = 0; c < 3; c++) {
                    R C = (a * p[3 * i + c] - p[3 * j + c] + b * p[3 * m + c]) * f;
                    p[3 * i + c] -= C * a * wi; p[3 * j + c] += C * wj; p[3 * m + c] -= C * b * wm;
                }
            } else {
                /* all at once: every triple sees the same cloth, so nothing travels; softened by how many share a point */
                memset(q, 0, sizeof(R) * 3 * n);
                for (int d = 0; d < s->nb; d++) {
                    int i = s->bi[3 * d], j = s->bi[3 * d + 1], m = s->bi[3 * d + 2];
                    R a = s->bw[2 * d], b = s->bw[2 * d + 1];
                    R wi = w[i], wj = w[j], wm = w[m];
                    R ws = a * a * wi + wj + b * b * wm;
                    if (ws == 0) continue;
                    R f = 1.0 / (3.4 * ws + s->bk[d] * a2);
                    for (int c = 0; c < 3; c++) {
                        R C = (a * p[3 * i + c] - p[3 * j + c] + b * p[3 * m + c]) * f;
                        q[3 * i + c] -= C * a * wi; q[3 * j + c] += C * wj; q[3 * m + c] -= C * b * wm;
                    }
                }
                for (int i = 0; i < 3 * n; i++) p[i] += q[i];
            }
        }
        /* cloth on cloth */
        if (s->layers) {
            if (k % every == 0) { npairs = pairs(s, s->selft * 2.1); if (npairs > worst) worst = npairs; }
            R T = s->selft, T2 = T * T;
            for (int i = 0; i < n; i++) for (int o = s->nstart[i]; o < s->nstart[i + 1]; o++) {
                int j = s->nitems[o];
                R dx = p[3 * i] - p[3 * j], dy = p[3 * i + 1] - p[3 * j + 1], dz = p[3 * i + 2] - p[3 * j + 2];
                R l2 = dx * dx + dy * dy + dz * dz;
                if (l2 >= T2 || l2 < 1e-16) continue;
                R wi = w[i], wj = w[j], ws = wi + wj;
                if (ws == 0) continue;
                R l = rsqrt_(l2), f = (T - l) / (l * ws);
                /* (soft: a third of the way each step, so a squeezed stack settles instead of shaking) */
                f *= 0.35;
                p[3 * i] += dx * f * wi; p[3 * i + 1] += dy * f * wi; p[3 * i + 2] += dz * f * wi;
                p[3 * j] -= dx * f * wj; p[3 * j + 1] -= dy * f * wj; p[3 * j + 2] -= dz * f * wj;
                R nx = dx / l, ny = dy / l, nz = dz / l;
                R rx = (p[3 * i] - x[3 * i]) - (p[3 * j] - x[3 * j]), ry = (p[3 * i + 1] - x[3 * i + 1]) - (p[3 * j + 1] - x[3 * j + 1]), rz = (p[3 * i + 2] - x[3 * i + 2]) - (p[3 * j + 2] - x[3 * j + 2]);
                R rn = rx * nx + ry * ny + rz * nz;
                rx -= rn * nx; ry -= rn * ny; rz -= rn * nz;
                if (s->calm && rn > 0) {
                    R bk = dmin(rn, (T - l) * 0.35) / ws;
                    x[3 * i] += nx * bk * wi; x[3 * i + 1] += ny * bk * wi; x[3 * i + 2] += nz * bk * wi;
                    x[3 * j] -= nx * bk * wj; x[3 * j + 1] -= ny * bk * wj; x[3 * j + 2] -= nz * bk * wj;
                }
                R h = s->muself / ws;
                p[3 * i] -= rx * h * wi; p[3 * i + 1] -= ry * h * wi; p[3 * i + 2] -= rz * h * wi;
                p[3 * j] += rx * h * wj; p[3 * j + 1] += ry * h * wj; p[3 * j + 2] += rz * h * wj;
            }
        }
        /* cloth on the body */
        if (s->nbt) {
            int nv3 = 3 * s->nbv;
            R *B1 = s->bn, *B0 = s->bn + nv3, *BN = s->bn + 2 * nv3;
            for (int i = 0; i < nv3; i++) { B1[i] = s->b0[i] * (1 - t1) + s->b1[i] * t1; B0[i] = s->b0[i] * (1 - t0) + s->b1[i] * t0; BN[i] = s->n0[i] * (1 - t1) + s->n1[i] * t1; }
            if (k % (every * 2) == 0) {
                /* the body half way through these steps */
                R h = dmin(1.0, (k + every) / (R)sub);
                for (int i = 0; i < nv3; i++) { q[i] = s->b0[i] * (1 - h) + s->b1[i] * h; q[nv3 + i] = s->n0[i] * (1 - h) + s->n1[i] * h; }
                int need = nearest(n, p, s->pm, s->nbv, q, s->nbt, s->bt, s->bm, q + nv3, s->rad, s->deep, s->start, s->items, s->cap, s->tri, s->dist, s->ball);
                if (need > s->cap) return -need;
            }
            for (int i = 0; i < n; i++) {
                int t = s->tri[i];
                if (t < 0 || w[i] == 0 || s->dist[i] > s->thick[i] + 0.008) continue;
                R *P = p + 3 * i;
                R wt[3], w2[3];
                int e = -1;
                const int *T = s->bt + 3 * t;
                R d2 = closest(P, B1 + 3 * T[0], B1 + 3 * T[1], B1 + 3 * T[2], wt, &e);
                for (int hop = 0; hop < 6 && e >= 0; hop++) {
                    int o = s->badj[3 * t + e];
                    if (o < 0 || !(s->bm[o] & s->pm[i])) break;
                    const int *U = s->bt + 3 * o;
                    int e2;
                    R dn = closest(P, B1 + 3 * U[0], B1 + 3 * U[1], B1 + 3 * U[2], w2, &e2);
                    if (dn >= d2 - 1e-14) break;
                    t = o; T = U; e = e2; d2 = dn; wt[0] = w2[0]; wt[1] = w2[1]; wt[2] = w2[2];
                }
                s->tri[i] = t;
                {
                    R c1[3], c0[3], nn[3];
                    const int a = 3 * T[0], b = 3 * T[1], c = 3 * T[2];
                    for (int d = 0; d < 3; d++) {
                        c1[d] = wt[0] * B1[a + d] + wt[1] * B1[b + d] + wt[2] * B1[c + d];
                        nn[d] = wt[0] * BN[a + d] + wt[1] * BN[b + d] + wt[2] * BN[c + d];
                    }
                    R l = rsqrt_(nn[0] * nn[0] + nn[1] * nn[1] + nn[2] * nn[2]) + 1e-12;
                    nn[0] /= l; nn[1] /= l; nn[2] /= l;
                    R d = (P[0] - c1[0]) * nn[0] + (P[1] - c1[1]) * nn[1] + (P[2] - c1[2]) * nn[2];
                    R pen = s->thick[i] - d;
                    if (pen <= 0 || d < -s->deep) continue;
                    if (-d > deepest) deepest = -d;
                    for (int d_ = 0; d_ < 3; d_++) c0[d_] = wt[0] * B0[a + d_] + wt[1] * B0[b + d_] + wt[2] * B0[c + d_];
                    /* no faster than vmax out of the body, so nothing is thrown */
                    R push = dmin(pen, s->vmax * dt);
                    P[0] += nn[0] * push; P[1] += nn[1] * push; P[2] += nn[2] * push;
                    R rx = P[0] - x[3 * i] - (c1[0] - c0[0]), ry = P[1] - x[3 * i + 1] - (c1[1] - c0[1]), rz = P[2] - x[3 * i + 2] - (c1[2] - c0[2]);
                    R rn = rx * nn[0] + ry * nn[1] + rz * nn[2];
                    rx -= rn * nn[0]; ry -= rn * nn[1]; rz -= rn * nn[2];
                    if (s->calm && rn > 0) { R bk = dmin(rn, push); x[3 * i] += nn[0] * bk; x[3 * i + 1] += nn[1] * bk; x[3 * i + 2] += nn[2] * bk; }
                    R tl = rsqrt_(rx * rx + ry * ry + rz * rz) + 1e-18;
                    R f = dmin(1.0, s->mu * push / tl);
                    P[0] -= rx * f; P[1] -= ry * f; P[2] -= rz * f;
                }
            }
        }
        if (s->floorz > -1e8) for (int i = 0; i < n; i++) if (w[i] > 0 && p[3 * i + 2] < s->floorz) {
            p[3 * i + 2] = s->floorz;
            p[3 * i] = x[3 * i] + (p[3 * i] - x[3 * i]) * 0.85; p[3 * i + 1] = x[3 * i + 1] + (p[3 * i + 1] - x[3 * i + 1]) * 0.85;
        }
        for (int i = 0; i < 3 * n; i++) { v[i] = (p[i] - x[i]) * idt; x[i] = p[i]; }
        /* the threads rub on one another: differences in speed die away, swinging as a whole does not */
        if (s->visc > 0) for (int dd = 0; dd < s->nd; dd++) {
            int d = (k & 1) ? s->nd - 1 - dd : dd;
            int i = s->di[2 * d], j = s->di[2 * d + 1];
            R wi = w[i], wj = w[j], ws = wi + wj;
            if (ws == 0) continue;
            R f = s->visc / ws;
            for (int c = 0; c < 3; c++) { R dv = (v[3 * i + c] - v[3 * j + c]) * f; v[3 * i + c] -= dv * wi; v[3 * j + c] += dv * wj; }
        }
    }
    s->stat[0] = worst; s->rstat[0] = deepest;
    return worst;
}
