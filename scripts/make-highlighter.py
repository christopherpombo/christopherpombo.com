"""Cut real highlighter strokes out of a photo into see-through masks; CSS tints them.
Source: commons.wikimedia.org "Artful highlighter pens drawing on paper.jpg",
by photosteve101, CC BY 2.0 (credit required).
Usage: python make-highlighter.py source.jpg src/assets/paper/"""
import sys
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

src, out = sys.argv[1:3]
im = Image.open(src).convert("RGB")
BOXES = {1: (60, 1150, 480, 1420)}   # the straight orange dash, bottom left
for n, box in BOXES.items():
    a = np.asarray(im.crop(box)).astype(float) / 255
    mx, mn = a.max(axis=2), a.min(axis=2)
    sat = (mx - mn) / np.maximum(mx, 1e-6)
    orange = (a[..., 0] > a[..., 1]) & (a[..., 1] > a[..., 2] + 0.08) & (a[..., 0] > 0.75)   # not the teal line, not the pen
    lab, k = ndi.label(ndi.binary_opening(orange & (sat > 0.35), iterations=2))
    keep = lab == (np.argmax(ndi.sum(orange, lab, range(1, k + 1))) + 1)
    keep = ndi.binary_dilation(keep, iterations=4)
    dens = np.clip((sat - 0.12) / (np.percentile(sat[keep], 97) - 0.12), 0, 1) * ndi.gaussian_filter(keep.astype(float), 1.2)
    ys, xs = np.nonzero(dens > 0.4)                              # level the stroke
    ang = np.degrees(np.arctan(np.polyfit(xs, ys, 1)[0]))
    m = Image.fromarray((dens * 255).astype(np.uint8)).rotate(ang, resample=Image.BICUBIC, expand=True)
    # Take the bow out: slide each column so the stroke's middle runs dead straight.
    # The rough edges and streaks move with it, so it still looks hand-drawn.
    d = np.asarray(m).astype(float)
    rows = np.arange(d.shape[0])[:, None]
    w = d.sum(axis=0)
    mid = np.where(w > 0, (d * rows).sum(axis=0) / np.maximum(w, 1), np.nan)
    ok = ~np.isnan(mid)
    mid = np.interp(np.arange(d.shape[1]), np.nonzero(ok)[0], mid[ok])
    mid = ndi.gaussian_filter1d(mid, 18, mode="nearest")
    target = np.median(mid)
    for x in range(d.shape[1]):
        d[:, x] = np.interp(rows[:, 0] + (mid[x] - target), rows[:, 0], d[:, x], left=0, right=0)
    m = Image.fromarray(d.round().astype(np.uint8))
    m = m.crop(m.point(lambda v: 255 if v > 60 else 0).getbbox())
    rgba = Image.merge("RGBA", [Image.new("L", m.size, 0)] * 3 + [m])
    rgba.save(f"{out}highlighter-{n}.webp", quality=80, method=6)
    print(n, m.size, round(ang, 1))
