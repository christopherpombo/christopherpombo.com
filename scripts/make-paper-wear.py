"""Wear for the graph-paper background: the creases of a real sheet and two bits of tape.
Sources (Unsplash License, free to use and modify, no credit required):
  creased paper: unsplash.com/photos/NxbuURLQqp8   tape: unsplash.com/photos/L9pXCSkmyQM
Usage: python make-paper-wear.py creased-paper.jpg tape.jpg src/assets/paper/"""
import sys
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

scr, tape, out = sys.argv[1:4]
CREASE = 0.42      # how hard the folds and fibres show

# --- Creases: a photo of a softly wrinkled sheet -> a shading layer (CSS multiplies it over the grid).
g = np.asarray(Image.open(scr).convert("L")).astype(float)
OUT_W = 1600
g = np.asarray(Image.fromarray(g.astype(np.uint8)).resize((OUT_W, round(OUT_W * g.shape[0] / g.shape[1])), Image.LANCZOS)).astype(float)
g = g / ndi.gaussian_filter(g, 260, mode="reflect")         # even out the lighting, keep the folds
def wrap(a, ov, axis):                                      # cross-fade the far edge into the near one so it repeats
    a = np.moveaxis(a, axis, 0); n = a.shape[0] - ov
    t = np.linspace(0, 1, ov).reshape(-1, *([1] * (a.ndim - 1)))
    out = a[:n].copy(); out[:ov] = a[:ov] * t + a[n:] * (1 - t)
    return np.moveaxis(out, 0, axis)
g = wrap(wrap(g, 220, 0), 220, 1)
g = ndi.gaussian_filter(g, 1.6)                             # folds only: drop the specks and grit
shade = 1 + (g - np.percentile(g, 90)) * CREASE
im = Image.fromarray(np.clip(shade * 255, 0, 255).round().astype(np.uint8))
im.save(out + "creases.webp", quality=62, method=6)
print("creases", im.size)

# --- Tape: black strips on white -> cream masking tape, keeping the real wrinkles and torn ends.
T = Image.open(tape).convert("L")
BOXES = {1: (964, 286, 1971, 898, -7), 2: (425, 2446, 1756, 3049, 5)}   # x0, y0, x1, y1, tilt
for n, (x0, y0, x1, y1, rot) in BOXES.items():
    c = np.asarray(T.crop((x0 - 30, y0 - 30, x1 + 30, y1 + 30))).astype(float)
    mask = ndi.binary_fill_holes(ndi.binary_opening(c < 120, iterations=2))
    lab, k = ndi.label(mask); mask = lab == (np.argmax(ndi.sum(mask, lab, range(1, k + 1))) + 1)
    alpha = ndi.gaussian_filter(mask.astype(float), 1.5) * 0.9
    wr = np.clip((c - np.median(c[mask])) / 120, -0.2, 1) * mask        # wrinkles and glare
    base = np.array([233, 224, 200.0])
    rgb = base[None, None] * (1 - 0.22 * np.clip(wr, 0, 1)[..., None]) + 14 * np.clip(-wr, 0, .2)[..., None]
    rgb *= 1 + 0.03 * ndi.gaussian_filter(np.random.default_rng(n).standard_normal(c.shape), 1)[..., None]
    im = Image.fromarray(np.dstack([np.clip(rgb, 0, 255), alpha * 255]).round().astype(np.uint8), "RGBA")
    im = im.rotate(rot, expand=True, resample=Image.BICUBIC)
    w = 250; im = im.resize((w, round(w * im.height / im.width)), Image.LANCZOS)
    im.save(f"{out}tape-{n}.webp", quality=80, method=6)
    print("tape", n, im.size)
