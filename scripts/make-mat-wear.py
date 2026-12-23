"""Wear for the graph-paper background: a scuff/scratch overlay and two bits of tape.
Sources (Unsplash License, free to use and modify, no credit required):
  scratches: unsplash.com/photos/itA0ybdIDTs   tape: unsplash.com/photos/L9pXCSkmyQM
Usage: python make-paper-wear.py scratches.jpg tape.jpg src/assets/paper/"""
import sys
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

scr, tape, out = sys.argv[1:4]
STRENGTH = 0.22

# --- Scuffs: bright scratches on a black board -> a see-through overlay.
g = np.asarray(Image.open(scr).convert("L")).astype(float)
H, W = g.shape
seam = int(np.argmax(np.abs(np.diff(g.mean(axis=1)[int(H * .4):int(H * .7)]))) + H * .4)
top, bot = g[20:seam - 25], g[seam + 25:H - 20]          # drop the board's join line
ov = 60; t = np.linspace(1, 0, ov)[:, None]
g = np.vstack([top[:-ov], top[-ov:] * t + bot[:ov] * (1 - t), bot[ov:]])
g = g - ndi.gaussian_filter(g, 40)                         # remove the board's own shading
s = np.clip(g / np.percentile(g, 99.7), 0, 1) ** 0.75
s = np.clip((s - 0.22) / 0.78, 0, 1)                      # drop the film grain between scratches
OUT_W = 1100
im = Image.fromarray((s * 255).astype(np.uint8)).resize((OUT_W, round(OUT_W * s.shape[0] / s.shape[1])), Image.LANCZOS)
s = np.asarray(im).astype(float) / 255
f = 70                                                     # fade to nothing at the edges so it repeats cleanly
wy = np.clip(np.minimum(np.arange(s.shape[0]), s.shape[0] - 1 - np.arange(s.shape[0])) / f, 0, 1)[:, None]
wx = np.clip(np.minimum(np.arange(s.shape[1]), s.shape[1] - 1 - np.arange(s.shape[1])) / f, 0, 1)[None, :]
s = s * wy * wx * STRENGTH
aw = np.clip(s * 0.95, 0, 1)                               # pale scratch: rubs the printed lines away
ad = np.clip(np.roll(s, (2, 1), (0, 1)) * 0.55, 0, 1)      # its darker edge: shows on blank paper
a = 1 - (1 - aw) * (1 - ad)
white, dark = np.array([253, 254, 255.0]), np.array([120, 136, 165.0])
rgb = (white * aw[..., None] + dark * (ad * (1 - aw))[..., None]) / np.maximum(a, 1e-6)[..., None]
Image.fromarray(np.dstack([rgb, a * 255]).round().astype(np.uint8), "RGBA").save(out + "scuffs.webp", quality=40, method=6, alpha_quality=45)
print("scuffs", im.size)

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
