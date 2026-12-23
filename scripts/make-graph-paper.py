"""Turn the CC0 engineering-paper scan into a seamless background tile.
Source: commons.wikimedia.org "Engineering paper with ruler (cropped scan).png" (CC0).
Usage: python make-graph-paper.py source.png src/assets/paper/graph-paper.webp"""
import sys
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, map_coordinates

src, out = sys.argv[1], sys.argv[2]
SQ_X, SQ_Y, PX = 20, 10, 44           # squares per tile, output px per square (2x of 22)
PAPER = np.array([233, 230, 221.0])   # site paper (--color-paper): dim, warm
INK = np.array([150, 160, 174.0])     # quiet slate, as on drafting paper (not school-notebook blue)     # blue the full-strength line reaches
LINE_GAIN, GRAIN_GAIN, MAX_INK = 0.8, 1.1, 1.0
INK_GAMMA = 1.15                       # >1 lets the thin, worn parts of a line drop out

im = np.asarray(Image.open(src).convert("RGB")).astype(float)
ink = im[:, :, 1] - im[:, :, 0]            # green line: G well above R
lum = im.mean(axis=2)

def centers(sig):
    thr = np.median(sig) + 0.35 * (sig.max() - np.median(sig))
    idx = np.where(sig > thr)[0]; groups = []
    for i in idx:
        if groups and i - groups[-1][-1] <= 3: groups[-1].append(i)
        else: groups.append([i])
    return [(float(np.average(g, weights=sig[g])), float(sig[g].sum())) for g in groups]

cols = centers(ink[1300:2600].mean(axis=0))
rows = [r for r in centers(ink[:, 300:3300].mean(axis=1)) if r[0] > 280]
def heavy(L):  # which index mod 5 carries the heavy line
    return max(range(5), key=lambda k: np.mean([s for i, (_, s) in enumerate(L) if i % 5 == k]))
hc, hr = heavy(cols), heavy(rows)
ci = hc + 5 if hc + 5 + SQ_X < len(cols) - 1 else hc
ri = [i for i in range(hr, len(rows), 5) if i >= 1 and i + SQ_Y + 1 < len(rows)][-1]
xs = np.array([c for c, _ in cols[ci - 1: ci + SQ_X + 2]])   # one extra square each side
ys = np.array([r for r, _ in rows[ri - 1: ri + SQ_Y + 2]])
print("cols", ci, xs[1], xs[-2], "rows", ri, ys[1], ys[-2])

# Resample so every printed line lands on the lattice (piecewise-linear between line centers).
M = PX                                         # margin = one square, used for the seam blend
ox = np.interp(np.arange(-M, SQ_X * PX + M) / PX, np.arange(-1, SQ_X + 2), xs)
oy = np.interp(np.arange(-M, SQ_Y * PX + M) / PX, np.arange(-1, SQ_Y + 2), ys)
yy, xx = np.meshgrid(oy, ox, indexing="ij")
def samp(a):
    return map_coordinates(gaussian_filter(a, 0.9), [yy, xx], order=1, mode="nearest")
L, K = samp(lum), samp(ink)

# Even out scanner shading; keep fibres and ink texture.
L = L / gaussian_filter(L, 45, mode="reflect")   # keeps creases and mottling, drops the big blotches that would visibly repeat
K = np.clip(K - gaussian_filter(K, 60, mode="reflect") * 0 - np.percentile(K, 20), 0, None)
K = K / np.percentile(K, 99.5)
grain = (L - 1.0) * (1 - np.clip(gaussian_filter(K, 1.2) * 5, 0, 1))  # fibre texture away from the lines

# Seam blend: cross-fade each edge with the content one tile away.
def seam(a):
    H, Wd = SQ_Y * PX, SQ_X * PX
    w = np.linspace(0, 1, M)
    a = a.copy()
    core = a[M:M + H, :].copy()
    core[:M // 2] = 0  # placeholder, replaced below
    a2 = a[M:M + H].copy()
    half = M; t = np.linspace(0.5, 1, half)[:, None]
    a2[:half] = a[M:M + half] * t + a[M + H:M + H + half] * (1 - t)
    a2[-half:] = a[M + H - half:M + H] * t[::-1] + a[M - half:M] * (1 - t[::-1])
    b = a2[:, M:M + Wd].copy(); t = t.T
    b[:, :half] = a2[:, M:M + half] * t + a2[:, M + Wd:M + Wd + half] * (1 - t)
    b[:, -half:] = a2[:, M + Wd - half:M + Wd] * t[:, ::-1] + a2[:, M - half:M] * (1 - t[:, ::-1])
    return b
K, grain = seam(K), seam(grain)

a = np.clip(K ** INK_GAMMA * LINE_GAIN, 0, MAX_INK)[..., None]
rgb = PAPER * (1 - a) + INK * a
rgb = rgb * (1 + GRAIN_GAIN * grain[..., None])
Image.fromarray(np.clip(rgb, 0, 255).round().astype(np.uint8)).save(out, quality=82, method=6)
print(out, rgb.shape)
