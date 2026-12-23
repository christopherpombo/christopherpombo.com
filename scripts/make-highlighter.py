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
    m = m.crop(m.point(lambda v: 255 if v > 60 else 0).getbbox())
    rgba = Image.merge("RGBA", [Image.new("L", m.size, 0)] * 3 + [m])
    rgba.save(f"{out}highlighter-{n}.webp", quality=80, method=6)
    print(n, m.size, round(ang, 1))
